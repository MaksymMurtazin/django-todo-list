from django.apps.registry import Apps
from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor


def normalize_tag_names(apps: Apps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    Tag = apps.get_model("todo", "Tag")
    Task = apps.get_model("todo", "Task")
    db = schema_editor.connection.alias
    tags = Tag.objects.using(db)
    links = Task.tags.through.objects.using(db)

    for tag in list(tags.all()):
        name = tag.name.strip().casefold()
        if name == tag.name:
            continue

        existing = tags.filter(name=name).first()
        if existing is None:
            tags.filter(pk=tag.pk).update(name=name)
            continue

        task_ids = links.filter(tag_id=tag.pk).values_list("task_id", flat=True)
        links.bulk_create(
            [links.model(tag_id=existing.pk, task_id=pk) for pk in task_ids],
            ignore_conflicts=True,
        )
        tag.delete(using=db)


class Migration(migrations.Migration):
    dependencies = [("todo", "0001_initial")]
    operations = [migrations.RunPython(normalize_tag_names, migrations.RunPython.noop)]
