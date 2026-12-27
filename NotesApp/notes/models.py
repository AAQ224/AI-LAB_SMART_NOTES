from django.db import models


class Tag(models.Model):
    name = models.CharField(max_length=64, unique=True)

    def __str__(self):
        return self.name


class Note(models.Model):
    tags = models.ManyToManyField(Tag, blank=True)
    title = models.CharField(max_length=200)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class AIUsage(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    operation = models.CharField(max_length=32)
    provider = models.CharField(max_length=16)
    model = models.CharField(max_length=200, null=True)
    input_tokens = models.PositiveBigIntegerField(null=True)
    output_tokens = models.PositiveBigIntegerField(null=True)
    duration_ms = models.PositiveBigIntegerField()
    error_code = models.CharField(max_length=24, blank=True, null=True)
    success = models.BooleanField()
    cost_usd = models.DecimalField(max_digits=24, decimal_places=12, null=True)
