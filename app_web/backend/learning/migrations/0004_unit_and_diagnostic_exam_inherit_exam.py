import django.db.models.deletion
from django.db import migrations, models


def remove_legacy_exam_data(apps, schema_editor):
    UnitExam = apps.get_model('learning', 'UnitExam')
    DiagnosticExam = apps.get_model('learning', 'DiagnosticExam')
    Exam = apps.get_model('learning', 'Exam')

    exam_ids = set(UnitExam.objects.values_list('exam_id', flat=True))
    exam_ids.update(DiagnosticExam.objects.values_list('exam_id', flat=True))
    if exam_ids:
        Exam.objects.filter(pk__in=exam_ids).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('learning', '0003_remove_lessonexamresult_lesson_exam_and_more'),
    ]

    operations = [
        migrations.RunPython(
            remove_legacy_exam_data,
            migrations.RunPython.noop,
        ),
        migrations.RemoveField(
            model_name='learner',
            name='diagnostic_exam',
        ),
        migrations.DeleteModel(
            name='DiagnosticExamResult',
        ),
        migrations.DeleteModel(
            name='UnitExamResult',
        ),
        migrations.DeleteModel(
            name='DiagnosticExam',
        ),
        migrations.DeleteModel(
            name='UnitExam',
        ),
        migrations.CreateModel(
            name='UnitExam',
            fields=[
                (
                    'exam_ptr',
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to='learning.exam',
                    ),
                ),
                (
                    'unit',
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='unit_exam',
                        to='learning.unit',
                    ),
                ),
            ],
            bases=('learning.exam',),
        ),
        migrations.CreateModel(
            name='DiagnosticExam',
            fields=[
                (
                    'exam_ptr',
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to='learning.exam',
                    ),
                ),
                (
                    'language',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='diagnostic_exams',
                        to='learning.language',
                    ),
                ),
            ],
            bases=('learning.exam',),
        ),
        migrations.CreateModel(
            name='UnitExamResult',
            fields=[
                (
                    'id',
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name='ID',
                    ),
                ),
                ('score', models.FloatField()),
                ('approved', models.BooleanField()),
                ('feedback', models.TextField(blank=True, default='')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                (
                    'learner',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='unit_exams_results',
                        to='learning.learner',
                    ),
                ),
                (
                    'unit_exam',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='results',
                        to='learning.unitexam',
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name='DiagnosticExamResult',
            fields=[
                (
                    'id',
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name='ID',
                    ),
                ),
                ('score', models.FloatField(blank=True, null=True)),
                ('feedback', models.TextField(blank=True, default='')),
                ('skill_breakdown', models.JSONField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                (
                    'diagnostic_exam',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='results',
                        to='learning.diagnosticexam',
                    ),
                ),
                (
                    'learner',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='diagnostic_exam_results',
                        to='learning.learner',
                    ),
                ),
                (
                    'level_assessed',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='diagnostic_results',
                        to='learning.level',
                    ),
                ),
            ],
        ),
        migrations.AddField(
            model_name='learner',
            name='diagnostic_exam',
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='assigned_learner',
                to='learning.diagnosticexamresult',
            ),
        ),
    ]
