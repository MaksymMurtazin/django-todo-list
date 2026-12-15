from typing import ClassVar

from django.db.models import F
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from todo.forms import TaskForm
from todo.models import Tag, Task


class TaskListView(ListView):
    queryset = Task.objects.prefetch_related("tags")
    paginate_by = 10


class TaskCreateView(CreateView):
    model = Task
    form_class = TaskForm
    success_url = reverse_lazy("todo:task-list")


class TaskUpdateView(UpdateView):
    model = Task
    form_class = TaskForm
    success_url = reverse_lazy("todo:task-list")


class TaskDeleteView(DeleteView):
    template_name = "todo/confirm_delete.html"
    extra_context: ClassVar = {"kind": "task", "cancel_url": "todo:task-list"}
    model = Task
    success_url = reverse_lazy("todo:task-list")


@require_POST
def toggle_task(request: HttpRequest, pk: int) -> HttpResponse:
    updated = Task.objects.filter(pk=pk).update(is_done=~F("is_done"))
    if not updated:
        raise Http404("Task not found")
    page = request.POST.get("page", "")
    if page.isdecimal() and page != "1":
        return redirect(reverse("todo:task-list", query={"page": page}))
    return redirect("todo:task-list")


class TagListView(ListView):
    model = Tag


class TagCreateView(CreateView):
    model = Tag
    fields = ("name",)
    success_url = reverse_lazy("todo:tag-list")


class TagUpdateView(UpdateView):
    model = Tag
    fields = ("name",)
    success_url = reverse_lazy("todo:tag-list")


class TagDeleteView(DeleteView):
    template_name = "todo/confirm_delete.html"
    extra_context: ClassVar = {"kind": "tag", "cancel_url": "todo:tag-list"}
    model = Tag
    success_url = reverse_lazy("todo:tag-list")
