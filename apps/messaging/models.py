# =============================================================================
# apps/messaging/models.py
# Created/updated: 2026-11-02
#
# LEGACY SCHEMA NOTICE
# The model in this module is UNMANAGED (Meta.managed = False). It is a
# read/write ORM mapping onto a pre-existing MySQL table on Google Cloud
# Platform. Django never issues DDL for it, so all schema changes belong in SQL;
# `db_table` is pinned to the legacy name and must not change.
#
# 1. `sender` and `receiver` both point at accounts.User. Django derives the
#    reverse accessor from the model name by default, which would give both
#    fields the same `message_set` name, so each one is given an explicit and
#    semantically meaningful related_name (sent_messages / received_messages).
# 2. `is_deleted` is a MySQL TINYINT flag flipped by the interface instead of a
#    hard DELETE, so message history survives for moderation. BooleanField makes
#    the 0/1 column behave as a real boolean in Python and templates.
# 3. `on_delete=DO_NOTHING` is retained from inspectdb because deletes are
#    governed by MySQL constraints, not by Django.
# =============================================================================

from django.db import models


class Message(models.Model):
    message_id = models.AutoField(primary_key=True)
    timestamp = models.DateTimeField()
    sender = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        related_name='sent_messages',
    )
    receiver = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        related_name='received_messages',
    )
    content = models.TextField()
    is_deleted = models.BooleanField()

    class Meta:
        managed = False
        db_table = 'Message'

    def __str__(self):
        return f'{self.sender} -> {self.receiver}: {self.content[:50]}'
