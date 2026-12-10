# Actualización v4 – Perfil público, calificaciones, guardados, chat y más

## Qué se agregó (el diseño actual NO se tocó)
- **Perfil público** de cualquier usuario: `/accounts/u/<usuario>/` (foto, bio, enlace, estadísticas, publicaciones).
- **👍 / 👎** en cada publicación (volver a pulsar quita la calificación).
- **Anclar** hasta 3 publicaciones al inicio de tu perfil (como TikTok).
- **Guardados**, **Me gustaron** y **No me gustaron** (pestañas privadas en tu perfil).
- **Compartir**: copiar enlace, WhatsApp, Telegram, Facebook, X, correo, menú nativo del celular y **enviar por mensaje** dentro del sitio.
- **Chat estilo Instagram** (`/mensajes/`): burbujas, ✓✓ de leído, mensajes en vivo, globo de no leídos en la barra, botón "Escribir al autor" en cada publicación.
- **Comentarios** y respuestas en las publicaciones.
- **Extras sorpresa**: seguir / seguidores / siguiendo, contador de vistas y de veces compartida, "Más populares" en el perfil, enviar una publicación por chat.

## Cómo actualizar
### 1) En tu computadora
1. Copia el contenido de este zip **encima** de tu proyecto (reemplaza archivos). **Conserva tu `db.sqlite3` y tu carpeta `media/`** (el zip no los trae a propósito).
2. `pip install -r requirements.txt`
3. `python manage.py migrate`   (crea las tablas nuevas, no borra datos)
4. `python manage.py runserver` y prueba.

### 2) Subir a GitHub
```
git rm --cached db.sqlite3        # la base de datos NO debe estar en GitHub
git add .
git commit -m "v4: perfil publico, reacciones, guardados, chat y comentarios"
git push
```
(`db.sqlite3` ya queda ignorado por el `.gitignore` incluido.)

### 3) En PythonAnywhere (andresmolina.pythonanywhere.com)
En una consola Bash:
```
cd ~/<tu-carpeta-del-proyecto>
git pull
pip install --user -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```
Luego, pestaña **Web → Reload**.
> Antes de `git pull` asegúrate de haber hecho `git rm --cached db.sqlite3` y subido ese cambio; así el pull no pisa la base de datos del servidor.

## Seguridad (importante antes de subir a GitHub)
`webplayground/settings.py` tiene la **contraseña de aplicación de Gmail** escrita en el código. Si tu repositorio es público, cualquiera puede verla. Revoca esa contraseña en tu cuenta de Google, crea otra y guárdala fuera del repositorio (por ejemplo, en una variable de entorno o un archivo `.env` ignorado por git). También conviene poner `DEBUG = False` en producción.
