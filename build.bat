@echo off
echo ========================================================
echo   GERANDO O SISTEMA DE COMPRAS (BUILD COMPLETO)
echo ========================================================
echo.

:: 1. Limpa a pasta dist antiga
if exist "dist" (
    echo [1/5] Limpando build antigo...
    rmdir /s /q "dist"
)
if exist "build" (
    rmdir /s /q "build"
)

:: 2. Roda o PyInstaller
echo [2/5] Compilando o aplicativo (isso pode demorar alguns minutos)...
py -m PyInstaller --noconfirm --clean --windowed --onedir --name "SistemaCompras" --icon="icone.ico" --add-data "icone.ico;." --collect-all customtkinter --collect-all pywin32 --hidden-import win32com --hidden-import win32com.client --hidden-import pywintypes main_ctk.py

if errorlevel 1 (
    echo.
    echo ========================================================
    echo   ERRO FATAL NA COMPILACAO!
    echo ========================================================
    pause
    exit /b
)

:: 3. Recria as pastas vazias essenciais do sistema
echo [3/5] Criando estrutura de pastas...
if not exist "dist\SistemaCompras\data" mkdir "dist\SistemaCompras\data"
if not exist "dist\SistemaCompras\data\backups" mkdir "dist\SistemaCompras\data\backups"
if not exist "dist\SistemaCompras\pedidos" mkdir "dist\SistemaCompras\pedidos"
if not exist "dist\SistemaCompras\pedidos\PDF_F1" mkdir "dist\SistemaCompras\pedidos\PDF_F1"
if not exist "dist\SistemaCompras\pedidos\PDF_F2" mkdir "dist\SistemaCompras\pedidos\PDF_F2"
if not exist "dist\SistemaCompras\pedidos\XML_F1" mkdir "dist\SistemaCompras\pedidos\XML_F1"
if not exist "dist\SistemaCompras\pedidos\XML_F2" mkdir "dist\SistemaCompras\pedidos\XML_F2"
if not exist "dist\SistemaCompras\excel_trabalho" mkdir "dist\SistemaCompras\excel_trabalho"
if not exist "dist\SistemaCompras\excel_trabalho\backups" mkdir "dist\SistemaCompras\excel_trabalho\backups"
if not exist "dist\SistemaCompras\logs" mkdir "dist\SistemaCompras\logs"

:: 4. Copia arquivos base (Config e Templates)
echo [4/5] Copiando configuracoes iniciais e templates...
if exist "config.json" (
    copy "config.json" "dist\SistemaCompras\config.json" >nul
)
if exist "templates" (
    xcopy /E /I /Y "templates" "dist\SistemaCompras\templates" >nul
)

:: 5. Copia a pasta de Dados de Entrada
echo [5/5] Copiando dados do ERP (movimento, fornecedores, etc)...
if exist "dados_entrada" (
    xcopy /E /I /Y "dados_entrada" "dist\SistemaCompras\dados_entrada" >nul
)

echo.
echo ========================================================
echo   BUILD CONCLUIDO COM SUCESSO!
echo   A pasta dist\SistemaCompras esta pronta para envio.
echo ========================================================
pause