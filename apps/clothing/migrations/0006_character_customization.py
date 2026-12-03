from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('clothing', '0005_personal_profile')]
    operations = [
        migrations.AddField('personalprofile', 'eye_shape', models.CharField(default='natural', max_length=20)),
        migrations.AddField('personalprofile', 'mouth', models.CharField(default='smile', max_length=20)),
        migrations.AddField('personalprofile', 'headphones', models.CharField(default='off', max_length=3)),
    ]
