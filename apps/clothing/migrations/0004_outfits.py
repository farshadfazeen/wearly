from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('clothing', '0003_wardrobe_management')]
    operations = [
        migrations.CreateModel(
            name='Outfit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('owner_key', models.CharField(db_index=True, max_length=100)),
                ('name', models.CharField(max_length=100)),
                ('occasion', models.CharField(blank=True, max_length=40)),
                ('style', models.CharField(blank=True, max_length=40)),
                ('weather', models.CharField(blank=True, max_length=20)),
                ('favourite', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('items', models.ManyToManyField(related_name='outfits', to='clothing.clothingitem')),
            ],
            options={'ordering': ['-created_at', '-pk']},
        ),
        migrations.CreateModel(
            name='OutfitPlan',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(db_index=True)),
                ('worn', models.BooleanField(default=False)),
                ('outfit', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='plans', to='clothing.outfit')),
            ],
            options={'ordering': ['date', 'pk'], 'constraints': [models.UniqueConstraint(fields=('outfit', 'date'), name='wearly_unique_outfit_day')]},
        ),
        migrations.CreateModel(
            name='CharacterSelection',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('owner_key', models.CharField(max_length=100, unique=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('outfit', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='character_selections', to='clothing.outfit')),
            ],
        ),
    ]
