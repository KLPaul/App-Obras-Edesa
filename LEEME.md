# Levantamiento de obras

1. Instalar Python 3.10 o superior.
2. En esta carpeta: `pip install -r requirements.txt`
3. Ejecutar: `python app.py`
4. Abrir http://localhost:5000

La base de datos `obras.db` se crea sola. Para respaldar, copie ese archivo.

## Usar desde el celular (misma red WiFi)
Windows PowerShell: `$env:HOST="0.0.0.0"; python app.py`
Mac/Linux: `HOST=0.0.0.0 python app.py`
Luego abra `http://IP-DE-LA-PC:5000` en el celular.

No hay usuarios ni contraseña: úselo así solo en una red de confianza.
No lo publique en internet sin agregar inicio de sesión.

## Publicar en Vercel
1. Instale Node.js (nodejs.org) y cree una cuenta en vercel.com.
2. En esta carpeta: `npx vercel login` y luego `npx vercel`
3. En el panel de Vercel, en su proyecto: Storage > Neon (Postgres) > conectarlo al proyecto.
   Debe crear la variable `DATABASE_URL`.
4. En Settings > Environment Variables agregue `APP_PASSWORD` con una clave larga.
5. Publique de nuevo: `npx vercel --prod`

Al entrar, el usuario puede ser cualquiera; la clave es `APP_PASSWORD`.
