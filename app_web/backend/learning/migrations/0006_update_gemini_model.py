from django.db import migrations


OLD_IDENTIFIER = "gemini-2.5-flash"
NEW_IDENTIFIER = "gemini-3.5-flash-lite"


def update_gemini_model(apps, schema_editor):
    LLM = apps.get_model("learning", "LLM")
    old_model = LLM.objects.filter(model_identifier=OLD_IDENTIFIER).first()
    if old_model is None:
        return

    existing = LLM.objects.filter(model_identifier=NEW_IDENTIFIER).exclude(pk=old_model.pk).first()
    if existing is not None:
        apps.get_model("learning", "AIConnection").objects.filter(
            selected_model_id=old_model.pk
        ).update(selected_model_id=existing.pk)
        old_model.is_active = False
        old_model.save(update_fields=["is_active"])
        return

    old_model.model_identifier = NEW_IDENTIFIER
    old_model.name = "Gemini 3.5 Flash Lite"
    old_model.release_year = 2026
    old_model.save(update_fields=["model_identifier", "name", "release_year"])


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0005_ai_models_selection"),
    ]

    operations = [
        migrations.RunPython(update_gemini_model, migrations.RunPython.noop),
    ]
