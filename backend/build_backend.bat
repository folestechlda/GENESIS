@echo off
REM ============================================================
REM Build do backend + frontend num unico GenesisSGE.exe
REM Correr dentro da venv:
REM   cd backend
REM   .\.venv\Scripts\Activate.ps1
REM   build_backend.bat
REM ============================================================
setlocal
cd /d "%~dp0"

echo [0/6] A verificar ambiente Python...
where python
python -c "import sys; print('PYTHON:', sys.executable)"
python -c "import uvicorn; print('uvicorn:', uvicorn.__version__)" || (
    echo [ERRO] uvicorn nao esta acessivel. Ativa a venv primeiro.
    exit /b 1
)
REM Copia manualmente a DLL do argon2 (vem do _argon2_cffi_bindings)
python -c "import _argon2_cffi_bindings, os; print(os.path.dirname(_argon2_cffi_bindings.__file__))"
python -c "import PyInstaller; print('PyInstaller:', PyInstaller.__version__)" || (
    echo [ERRO] PyInstaller nao esta instalado. Corre: pip install pyinstaller
    exit /b 1
)
python -c "import passlib.handlers.argon2; import argon2; print('argon2 OK')" || (
    echo [ERRO] passlib/argon2-cffi em falta. Corre: pip install passlib argon2-cffi
    exit /b 1
)

echo [1/6] A limpar builds antigos...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist GenesisSGE.spec del /f /q GenesisSGE.spec

echo [2/6] A compilar o frontend (npm run build)...
pushd ..\frontend
call npm run build
if errorlevel 1 (
    echo [ERRO] npm run build falhou.
    popd
    exit /b 1
)
popd

echo [3/6] A copiar frontend\dist para backend\frontend_dist...
if exist frontend_dist rmdir /s /q frontend_dist
xcopy /E /I /Y ..\frontend\dist frontend_dist
if errorlevel 1 (
    echo [ERRO] Falha ao copiar frontend.
    exit /b 1
)

echo [4/6] A compilar com PyInstaller...
python -m PyInstaller --noconfirm --clean --onefile --noconsole ^
  --name GenesisSGE ^
  --icon=icone.ico ^
  --add-data "frontend_dist;frontend_dist" ^
  --collect-all uvicorn ^
  --collect-all fastapi ^
  --collect-all starlette ^
  --collect-all passlib ^
  --collect-all argon2 ^
  --collect-all _argon2_cffi_bindings ^
  --collect-data passlib ^
  --copy-metadata passlib ^
  --copy-metadata argon2-cffi ^
  --copy-metadata argon2-cffi-bindings ^
  --hidden-import=passlib.handlers.argon2 ^
  --hidden-import=passlib.handlers.bcrypt ^
  --hidden-import=passlib.handlers.sha2_crypt ^
  --hidden-import=argon2 ^
  --hidden-import=_argon2_cffi_bindings ^
  --hidden-import=python_multipart ^
  --hidden-import=alembic ^
  run_server.py

  
if errorlevel 1 (
    echo [ERRO] PyInstaller falhou.
    exit /b 1
)

echo [5/6] A garantir que dist\data\ NAO leva dados de teste...
if exist dist\data rmdir /s /q dist\data
mkdir dist\data
echo (vazio - o .exe cria a base de dados no primeiro arranque) > dist\data\.gitkeep

echo [6/6] A verificar que o .exe foi gerado...
if not exist dist\GenesisSGE.exe (
    echo [ERRO] dist\GenesisSGE.exe nao foi gerado.
    exit /b 1
)
for %%F in (dist\GenesisSGE.exe) do echo   EXE: %%~fF  (%%~zF bytes)

echo.
echo ============================================================
echo  BUILD CONCLUIDO
echo ============================================================
pause