# Workflows de GitHub Actions

## `build.yml` · Compilar ejecutables

Compila la aplicación con PyInstaller en Ubuntu, Windows y macOS, y arma los
paquetes `ALBIOSTOCK-linux.tar.gz`, `ALBIOSTOCK-windows.zip` y
`ALBIOSTOCK-macos.zip`. Se puede ejecutar a mano desde la pestaña Actions o al
publicar un tag de versión (`v*`); en ese caso los paquetes quedan adjuntos en
la Release correspondiente.

## `tests.yml` · Pruebas

Ejecuta las pruebas unitarias en cada push y pull request, en los tres
sistemas operativos. En Linux también prueba la interfaz de Tkinter con Xvfb,
una base temporal y ajustes aislados.
