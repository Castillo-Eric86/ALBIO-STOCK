# Workflows de GitHub Actions

Automatizaciones del repositorio. Son públicas y no guardan secretos.

## `build.yml` · Compilar ejecutables

Compila la aplicación con PyInstaller en Ubuntu, Windows y macOS, y arma los
paquetes `ALBIOSTOCK-linux.tar.gz`, `ALBIOSTOCK-windows.zip` y
`ALBIOSTOCK-macos.zip`. Se puede ejecutar a mano desde la pestaña Actions o al
publicar un tag de versión (`v*`); en ese caso los paquetes quedan adjuntos en
la Release correspondiente.

## `tests.yml` · Pruebas

Ejecuta las pruebas unitarias en cada push y pull request, en los tres
sistemas operativos.

## ¿Es seguro?

- No hay contraseñas, claves ni tokens guardados en el repositorio.
- Se usa el token automático de GitHub, que sólo dura lo que dura la ejecución
  y está limitado a este repositorio.
- Los workflows no ejecutan código de terceros: la compilación sólo corre a
  mano o con tags del propio repositorio.
- Estos archivos no revelan nada que no esté ya en el código publicado.
