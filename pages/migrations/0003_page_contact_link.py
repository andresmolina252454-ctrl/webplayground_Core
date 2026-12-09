from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pages', '0002_page_author_image_video'),
    ]

    operations = [
        migrations.AddField(
            model_name='page',
            name='contact',
            field=models.CharField(
                blank=True,
                help_text='Teléfono, WhatsApp, correo electrónico o usuario de contacto.',
                max_length=150,
                null=True,
                verbose_name='Contacto (opcional)',
            ),
        ),
        migrations.AddField(
            model_name='page',
            name='link',
            field=models.URLField(
                blank=True,
                help_text='Enlace externo relacionado con la publicación (ej. https://...).',
                max_length=250,
                null=True,
                verbose_name='Enlace (opcional)',
            ),
        ),
    ]
