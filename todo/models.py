from typing import Any

from django.db import models


class Tag(models.Model):
    name = models.CharField(max_length=63, unique=True)

    class Meta:
        ordering = ("id",)

    def clean(self) -> None:
        super().clean()
        if self.name:
            self.name = self.name.strip().casefold()

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Direct ORM writes skip model validation.
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Task(models.Model):
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    deadline = models.DateTimeField(null=True, blank=True)
    is_done = models.BooleanField(default=False)
    tags = models.ManyToManyField(Tag, related_name="tasks", blank=True)

    class Meta:
        ordering = ("is_done", "-created_at", "-id")

    def __str__(self) -> str:
        return self.content
