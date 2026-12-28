import uuid

from django.contrib.auth import get_user_model
from django.db import IntegrityError, models, transaction
from django.db.models import F, Q
from django.utils import timezone

from . import utils

User = get_user_model()


class ServerFilteredManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class Server(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid7)
    owner = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)

    name = models.CharField(max_length=100, default="")
    icon = models.CharField(max_length=200, default="", blank=True)

    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    objects = models.Manager()
    valid_objects = ServerFilteredManager()

    def __str__(self):
        return self.name


class ServerInviteFilteredManager(models.Manager):
    def get_queryset(self):
        now = timezone.now()
        return (
            super()
            .get_queryset()
            .filter(
                Q(max_uses__isnull=True) | Q(uses__lt=F("max_uses")),
                Q(expires_at__isnull=True) | Q(expires_at__gt=now),
                is_deleted=False,
            )
        )


class ServerInvite(models.Model):
    MAX_CODE_GENERATION_RETRIES = 10

    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid7)

    inviter = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    server = models.ForeignKey(Server, on_delete=models.CASCADE)

    code = models.CharField(max_length=16, unique=True, default=utils.generate_code)

    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, default=utils.time_in_a_week)

    uses = models.IntegerField(default=0)
    max_uses = models.IntegerField(null=True, blank=True)

    objects = models.Manager()
    valid_objects = ServerInviteFilteredManager()

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        if self.pk:
            return super().save(*args, **kwargs)

        for _ in range(self.MAX_CODE_GENERATION_RETRIES):
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                self.code = utils.generate_code()

        raise IntegrityError("Failed to generate unique invite code!")

    @property
    def is_expired(self):
        can_expire = self.expires_at and self.max_uses
        no_uses_left = self.max_uses and self.uses >= self.max_uses
        expired_by_time = self.expires_at and (timezone.now() > self.expires_at)

        if not can_expire:
            return False

        elif no_uses_left or expired_by_time:
            return True

        return False


class ServerMember(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid7)

    user = models.ForeignKey(User, null=True, on_delete=models.CASCADE)
    server = models.ForeignKey(Server, on_delete=models.CASCADE)

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(fields=["user", "server"], name="unique_user_per_server"),
        )

    def __str__(self):
        server_name = self.server.name
        server_id = self.server.is_deleted
        username = self.user.username
        user_id = self.user.id

        return f"Server: {server_name} ({server_id}) | User: {username} ({user_id})"


class ServerBan(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid7)

    user = models.ForeignKey(User, null=True, on_delete=models.CASCADE)
    server = models.ForeignKey(Server, on_delete=models.CASCADE)

    reason = models.CharField(max_length=200, default="", blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        server_name = self.server.name
        server_id = self.server.is_deleted
        username = self.user.username
        user_id = self.user.id

        return f"Server: {server_name} ({server_id}) | User: {username} ({user_id})"
