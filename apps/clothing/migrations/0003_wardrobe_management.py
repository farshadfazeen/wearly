from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('clothing', '0002_clothing_suggestions')]
    operations = [
        migrations.AddField('clothingitem', 'favourite', models.BooleanField(default=False)),
        migrations.AddField('clothingitem', 'in_laundry', models.BooleanField(default=False)),
        migrations.CreateModel(
            name='WearEvent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(db_index=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('item', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='wear_events', to='clothing.clothingitem')),
            ],
            options={'ordering': ['-date'], 'constraints': [models.UniqueConstraint(fields=('item', 'date'), name='wearly_unique_daily_wear')]},
        ),
        migrations.CreateModel(
            name='Collection',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('owner_key', models.CharField(db_index=True, max_length=100)),
                ('name', models.CharField(max_length=80)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('items', models.ManyToManyField(blank=True, related_name='collections', to='clothing.clothingitem')),
            ],
            options={'ordering': ['name', 'pk'], 'constraints': [models.UniqueConstraint(fields=('owner_key', 'name'), name='wearly_unique_collection')]},
        ),
    ]
