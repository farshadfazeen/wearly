from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('clothing', '0004_outfits')]
    operations = [
        migrations.CreateModel(
            name='PersonalProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('owner_key', models.CharField(max_length=100, unique=True)),
                ('display_name', models.CharField(blank=True, max_length=60)),
                ('username', models.CharField(blank=True, max_length=30)),
                ('bio', models.CharField(blank=True, max_length=180)),
                ('skin', models.CharField(default='warm', max_length=20)),
                ('hair_color', models.CharField(default='black', max_length=20)),
                ('hair_style', models.CharField(default='waves', max_length=20)),
                ('face', models.CharField(default='oval', max_length=20)),
                ('eyes', models.CharField(default='brown', max_length=20)),
                ('beard', models.CharField(default='none', max_length=20)),
                ('glasses', models.CharField(default='none', max_length=20)),
                ('currency', models.CharField(default='LKR', max_length=3)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
    ]
