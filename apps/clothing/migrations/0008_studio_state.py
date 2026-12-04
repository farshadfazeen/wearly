from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('clothing', '0007_account_recovery')]
    operations = [migrations.AddField(model_name='personalprofile', name='studio_state', field=models.JSONField(default=dict, blank=True))]
