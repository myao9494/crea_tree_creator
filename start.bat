@echo off
REM =============================================================================
REM start.bat - Creo Tree Creator 起動スクリプト (Windows版)
REM
REM 機能:
REM   1. Python 仮想環境 (.venv) が存在しない場合は自動作成し、依存パッケージをインストール
REM   2. ポート 8777 を使用しているプロセスが存在する場合は強制終了してからサーバーを起動
REM   3. FastAPI サーバーをポート 8777 で起動
REM
REM 使い方:
REM   start.bat をダブルクリック または コマンドプロンプトから実行
REM
REM 会社環境 (npm 不可) での利用:
REM   pip のみで動作します。フロントエンドはビルド済みの frontend\dist\ を配信します。
REM =============================================================================

chcp 65001 > nul
setlocal enabledelayedexpansion

set PORT=8777
set VENV_DIR=.venv
set REQUIREMENTS=requirements.txt

echo =============================================
echo   Creo Tree Creator - 起動スクリプト
echo =============================================
echo.

REM -------------------------------------------------------
REM Step 1: 仮想環境のセットアップ
REM -------------------------------------------------------
echo [1/3] 仮想環境を確認しています...

if not exist "%VENV_DIR%\Scripts\python.exe" (
    echo       仮想環境が見つかりません。作成します...

    REM python コマンドの確認
    where python >nul 2>&1
    if errorlevel 1 (
        where python3 >nul 2>&1
        if errorlevel 1 (
            echo [エラー] Python が見つかりません。Python 3.10以上をインストールしてください。
            echo         https://www.python.org/downloads/
            pause
            exit /b 1
        )
        set PYTHON_CMD=python3
    ) else (
        set PYTHON_CMD=python
    )

    echo       %PYTHON_CMD% を使用して仮想環境を作成します。
    %PYTHON_CMD% -m venv %VENV_DIR%
    if errorlevel 1 (
        echo [エラー] 仮想環境の作成に失敗しました。
        pause
        exit /b 1
    )
    echo       仮想環境を作成しました: %VENV_DIR%
)

REM 依存パッケージのインストール
if exist "%REQUIREMENTS%" (
    echo       依存パッケージをインストールしています (requirements.txt)...
    "%VENV_DIR%\Scripts\pip.exe" install -r %REQUIREMENTS% --quiet
    if errorlevel 1 (
        echo [エラー] パッケージのインストールに失敗しました。
        pause
        exit /b 1
    )
    echo       インストール完了。
) else (
    echo       警告: requirements.txt が見つかりません。スキップします。
)

echo       [OK] 仮想環境セットアップ完了
echo.

REM -------------------------------------------------------
REM Step 2: ポート 8777 の解放
REM -------------------------------------------------------
echo [2/3] ポート %PORT% を確認しています...

REM ポートを使用しているPIDを取得して強制終了
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr ":%PORT% " ^| findstr "LISTENING"') do (
    echo       ポート %PORT% を使用しているプロセス (PID: %%a) を停止します...
    taskkill /F /PID %%a >nul 2>&1
    echo       [OK] プロセスを停止しました。
    timeout /t 1 /nobreak > nul
    goto :port_cleared
)
echo       [OK] ポート %PORT% は空いています。
:port_cleared

echo.

REM -------------------------------------------------------
REM Step 3: FastAPI サーバーの起動
REM -------------------------------------------------------
echo [3/3] FastAPI サーバーを起動しています...
echo.
echo   URL: http://localhost:%PORT%
echo   API ドキュメント: http://localhost:%PORT%/docs
echo.
echo   停止するには Ctrl+C を押してください。
echo =============================================
echo.

set PYTHONPATH=%~dp0
"%VENV_DIR%\Scripts\uvicorn.exe" src.main:app --host 0.0.0.0 --port %PORT% --reload

pause
