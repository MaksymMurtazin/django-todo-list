from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from todo.models import Tag, Task


class TaskTests(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.home = Tag.objects.create(name="home")
        cls.shop = Tag.objects.create(name="shop")
        cls.task = Task.objects.create(content="Buy carrots")
        cls.task.tags.add(cls.shop)

    def test_home_orders_each_status_by_creation_time(self) -> None:
        done = Task.objects.create(content="Wash dishes", is_done=True)
        newest = Task.objects.create(content="Clean windows")
        older = Task.objects.create(content="Do laundry", is_done=True)
        Task.objects.filter(pk=older.pk).update(
            created_at=timezone.now() - timedelta(days=1)
        )
        response = self.client.get("/")
        self.assertQuerySetEqual(
            response.context["task_list"], [newest, self.task, done, older]
        )
        for label in ("Buy carrots", "Created:", "shop", "Complete", "Undo"):
            self.assertContains(response, label)
        self.assertNotContains(response, "Deadline:")

    def test_tags_are_prefetched_for_current_page(self) -> None:
        for i in range(4):
            Task.objects.create(content=f"Item {i}").tags.add(self.home, self.shop)
        # Count, tasks on this page and their tags.
        with self.assertNumQueries(3):
            self.client.get("/")

    def test_task_pagination_preserves_order_and_navigation(self) -> None:
        tasks = Task.objects.bulk_create([Task(content=f"Item {i}") for i in range(10)])
        first = self.client.get("/")
        self.assertQuerySetEqual(first.context["task_list"], list(reversed(tasks)))
        self.assertContains(first, 'href="?page=2"')
        self.assertNotContains(first, 'rel="prev"')

        last = self.client.get("/?page=2")
        self.assertQuerySetEqual(last.context["task_list"], [self.task])
        self.assertContains(last, 'href="?page=1"')
        self.assertNotContains(last, 'rel="next"')

    def test_one_page_needs_no_pagination_links(self) -> None:
        self.assertNotContains(self.client.get("/"), 'aria-label="Task pages"')

    def test_toggle_returns_to_current_page(self) -> None:
        Task.objects.bulk_create([Task(content=f"Item {i}") for i in range(10)])
        url = reverse("todo:task-toggle", args=[self.task.pk])
        for _ in range(2):
            self.assertRedirects(self.client.post(url, {"page": "2"}), "/?page=2")

    def test_create_with_only_content(self) -> None:
        response = self.client.post(reverse("todo:task-create"), {"content": "Read"})
        self.assertRedirects(response, "/")
        task = Task.objects.get(content="Read")
        self.assertFalse(task.is_done)
        self.assertIsNone(task.deadline)
        self.assertFalse(task.tags.exists())
        self.assertIsNotNone(task.created_at)

    def test_create_with_deadline_and_shared_tags(self) -> None:
        response = self.client.post(
            reverse("todo:task-create"),
            {
                "content": "Get groceries",
                "tags": [self.home.pk, self.shop.pk],
                "deadline": "2026-10-16T14:30",
            },
            follow=True,
        )
        task = Task.objects.get(content="Get groceries")
        self.assertQuerySetEqual(task.tags.all(), [self.home, self.shop])
        self.assertEqual(self.shop.tasks.count(), 2)
        self.assertContains(response, "Deadline:")
        self.assertContains(response, "2:30 p.m.")
        edit = self.client.get(reverse("todo:task-update", args=[task.pk]))
        self.assertContains(edit, 'value="2026-10-16T14:30"')

    def test_update_replaces_tags_and_preserves_creation_date(self) -> None:
        created = self.task.created_at
        response = self.client.post(
            reverse("todo:task-update", args=[self.task.pk]),
            {"content": "Water plants", "tags": [self.home.pk], "is_done": "on"},
        )
        self.assertRedirects(response, "/")
        self.task.refresh_from_db()
        self.assertEqual(self.task.content, "Water plants")
        self.assertTrue(self.task.is_done)
        self.assertEqual(self.task.created_at, created)
        self.assertQuerySetEqual(self.task.tags.all(), [self.home])

    def test_invalid_task_is_not_saved(self) -> None:
        for data in ({"content": " "}, {"content": "Read", "deadline": "invalid"}):
            with self.subTest(data=data):
                response = self.client.post(reverse("todo:task-create"), data)
                self.assertTrue(response.context["form"].errors)
                self.assertEqual(Task.objects.count(), 1)

    def test_complete_and_undo_require_post_and_csrf(self) -> None:
        url = reverse("todo:task-toggle", args=[self.task.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(Client(enforce_csrf_checks=True).post(url).status_code, 403)
        for status in (True, False):
            self.assertRedirects(self.client.post(url), "/")
            self.task.refresh_from_db()
            self.assertEqual(self.task.is_done, status)

    def test_toggle_unknown_task(self) -> None:
        response = self.client.post(reverse("todo:task-toggle", args=[999]))
        self.assertEqual(response.status_code, 404)

    def test_delete_task_leaves_tags(self) -> None:
        url = reverse("todo:task-delete", args=[self.task.pk])
        self.assertContains(self.client.get(url), self.task.content)
        self.assertTrue(Task.objects.exists())
        self.assertRedirects(self.client.post(url), "/")
        self.assertFalse(Task.objects.exists())
        self.assertTrue(Tag.objects.filter(pk=self.shop.pk).exists())


class TagTests(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.tag = Tag.objects.create(name="work")
        cls.task = Task.objects.create(content="Check email")
        cls.task.tags.add(cls.tag)

    def test_create_and_list_tag(self) -> None:
        response = self.client.post(reverse("todo:tag-create"), {"name": "home"})
        self.assertRedirects(response, "/tags/")
        self.assertContains(self.client.get("/tags/"), "home")

    def test_duplicate_tag_is_rejected(self) -> None:
        response = self.client.post(reverse("todo:tag-create"), {"name": "work"})
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Tag.objects.count(), 1)

    def test_tag_creation_ignores_case(self) -> None:
        Tag.objects.create(name="home")
        response = self.client.post(reverse("todo:tag-create"), {"name": "Home"})
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Tag.objects.filter(name__iexact="home").count(), 1)

    def test_tag_update_cannot_duplicate_another_name(self) -> None:
        other = Tag.objects.create(name="home")
        url = reverse("todo:tag-update", args=[other.pk])
        response = self.client.post(url, {"name": "WORK"})
        self.assertIn("name", response.context["form"].errors)
        other.refresh_from_db()
        self.assertEqual(other.name, "home")

    def test_direct_tag_creation_normalizes_unicode(self) -> None:
        tag = Tag.objects.create(name="Робота")
        self.assertEqual(tag.name, "робота")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Tag.objects.create(name="РОБОТА")

    def test_rename_appears_on_home_page(self) -> None:
        url = reverse("todo:tag-update", args=[self.tag.pk])
        self.assertRedirects(self.client.post(url, {"name": "office"}), "/tags/")
        self.assertContains(self.client.get("/"), "office")

    def test_delete_tag_keeps_task(self) -> None:
        url = reverse("todo:tag-delete", args=[self.tag.pk])
        self.assertContains(self.client.get(url), self.tag.name)
        self.assertTrue(Tag.objects.exists())
        self.assertRedirects(self.client.post(url), "/tags/")
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())
        self.assertFalse(self.task.tags.exists())
        self.assertFalse(Tag.objects.exists())

    def test_navigation_on_every_page(self) -> None:
        for model, obj in (("task", self.task), ("tag", self.tag)):
            for action in ("list", "create", "update", "delete"):
                args = [obj.pk] if action in ("update", "delete") else []
                url = reverse(f"todo:{model}-{action}", args=args)
                with self.subTest(url=url):
                    response = self.client.get(url)
                    self.assertContains(response, '<a href="/">Home</a>', html=True)
                    self.assertContains(
                        response, '<a href="/tags/">Tags</a>', html=True
                    )
