import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name='ClothingItem',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('owner_key', models.CharField(db_index=True, max_length=100)),
                ('name', models.CharField(max_length=120)),
                ('category', models.CharField(max_length=40)),
                ('subcategory', models.CharField(blank=True, max_length=40)),
                ('primary_color', models.CharField(max_length=30)),
                ('secondary_color', models.CharField(blank=True, max_length=30)),
                ('brand', models.CharField(blank=True, max_length=100)),
                ('size', models.CharField(blank=True, max_length=40)),
                ('material', models.CharField(blank=True, max_length=80)),
                ('purchase_price', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ('currency', models.CharField(default='LKR', max_length=3)),
                ('purchase_date', models.DateField(blank=True, null=True)),
                ('notes', models.TextField(blank=True)),
                ('image', models.BinaryField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['-created_at']},
        ),
    ]
