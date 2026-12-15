from django.db import migrations, models
import django.db.models.deletion


KILO_MODEL = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
GEMINI_MODEL = "gemini-3.5-flash-lite"


def seed_ai_catalog(apps, schema_editor):
    AIProvider = apps.get_model("learning", "AIProvider")
    LLM = apps.get_model("learning", "LLM")

    kilo, _ = AIProvider.objects.get_or_create(
        slug="kilo-gateway",
        defaults={"name": "Kilo Gateway", "is_active": True},
    )
    gemini, _ = AIProvider.objects.get_or_create(
        slug="google-gemini",
        defaults={"name": "Google Gemini", "is_active": True},
    )
    LLM.objects.get_or_create(
        model_identifier=KILO_MODEL,
        defaults={
            "name": "Kilo Gateway · modelo gratuito",
            "provider": kilo,
            "release_year": 2026,
            "is_active": True,
            "context_window": 131072,
            "reasoning": True,
            "parameters": "OpenAI-compatible gateway",
        },
    )
    LLM.objects.get_or_create(
        model_identifier=GEMINI_MODEL,
        defaults={
            "name": "Gemini 2.5 Flash",
            "provider": gemini,
            "release_year": 2025,
            "is_active": True,
            "context_window": 1048576,
            "reasoning": True,
            "parameters": "low-latency",
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0004_unit_and_diagnostic_exam_inherit_exam"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiconnection",
            name="selected_model",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="selected_connections",
                to="learning.aimodel",
            ),
        ),
        migrations.RunPython(seed_ai_catalog, migrations.RunPython.noop),
    ]
