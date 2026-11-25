"""
Миграция 0002 — замена стандартного UserManager на кастомный.

При создании кастомной модели пользователя с переопределённым
UserManager Django автоматически добавляет в Meta.managers ссылку
на новый менеджер. Эта миграция фиксирует это изменение.
"""
# Generated manually — Django management commands are not available
# in the current virtual environment.

from django.db import migrations

from accounts.models import UserManager


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='user',
            options={
                'verbose_name': 'Пользователь',
                'verbose_name_plural': 'Пользователи',
                'ordering': ['-date_joined'],
            },
        ),
        migrations.AlterModelManagers(
            name='user',
            managers=[
                ('objects', UserManager()),
            ],
        ),
    ]
