from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('clothing', '0001_initial')]
    operations = [
        migrations.AddField('clothingitem', 'style', models.CharField(blank=True, max_length=40)),
        migrations.AddField('clothingitem', 'occasion', models.CharField(blank=True, max_length=40)),
    ]
