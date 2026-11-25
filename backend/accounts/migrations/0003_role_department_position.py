"""
Миграция 0003 — добавление справочников Role, Department, Position.

Изменения:
- User.role: CharField(TextChoices) → ForeignKey на Role
- ManagerProfile.department: CharField → ForeignKey на Department
- ManagerProfile.position: CharField → ForeignKey на Position
- Новые модели: Role, Department, Position
"""
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_alter_user_managers'),
    ]

    operations = [
        # 1. Создаём справочники
        migrations.CreateModel(
            name='Role',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='Уникальное название роли', max_length=50, unique=True, verbose_name='Название роли')),
            ],
            options={
                'verbose_name': 'Роль',
                'verbose_name_plural': 'Роли',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Department',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='Уникальное название отдела', max_length=100, unique=True, verbose_name='Название отдела')),
            ],
            options={
                'verbose_name': 'Отдел',
                'verbose_name_plural': 'Отделы',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Position',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='Уникальное название должности', max_length=100, unique=True, verbose_name='Название должности')),
            ],
            options={
                'verbose_name': 'Должность',
                'verbose_name_plural': 'Должности',
                'ordering': ['name'],
            },
        ),

        # 2. Заполняем справочники (RunPython)
        migrations.RunPython(
            code=lambda apps, schema_editor: (
                [apps.get_model('accounts', 'Role').objects.get_or_create(name=n)
                 for n in ('Клиент', 'Менеджер', 'Администратор')]
            ),
            reverse_code=migrations.RunPython.noop,
        ),

        # 3. User.role: CharField → FK на Role
        migrations.AlterField(
            model_name='user',
            name='role',
            field=models.ForeignKey(
                help_text='Роль пользователя в системе',
                on_delete=django.db.models.deletion.PROTECT,
                related_name='users',
                to='accounts.role',
                verbose_name='Роль',
            ),
        ),

        # 4. ManagerProfile.department: CharField → FK на Department
        migrations.AlterField(
            model_name='managerprofile',
            name='department',
            field=models.ForeignKey(
                blank=True,
                help_text='Отдел, в котором работает менеджер',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='managers',
                to='accounts.department',
                verbose_name='Отдел',
            ),
        ),

        # 5. ManagerProfile.position: CharField → FK на Position
        migrations.AlterField(
            model_name='managerprofile',
            name='position',
            field=models.ForeignKey(
                blank=True,
                help_text='Должность менеджера',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='holders',
                to='accounts.position',
                verbose_name='Должность',
            ),
        ),
    ]
