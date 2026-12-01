from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone
from .models import TaskTable


@shared_task
def send_due_task_reminders():
    now = timezone.now()
    due_tasks = TaskTable.objects.filter(
        reminder_time__lte=now,
        completed=False,
        reminder_sent=False,
    ).select_related("user")

    sent_count = 0
    for task in due_tasks:
        if not task.user or not task.user.email:
            continue

        send_mail(
            subject=f"Task Reminder: {task.title}",
            message=task.description or f"Reminder: '{task.title}' is due now.",
            from_email=None,
            recipient_list=[task.user.email],
            fail_silently=False,
        )
        task.reminder_sent = True
        task.save(update_fields=["reminder_sent"])
        sent_count += 1

    return f"Sent {sent_count} reminders"