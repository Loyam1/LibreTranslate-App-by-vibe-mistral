@echo off
chcp 65001 >nul
echo ============================================
echo  LibreTranslate ES-FR - installation
echo  (traduction locale espagnol -^> francais)
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python n'est pas dans le PATH. Installez Python 3.10+ depuis python.org
    pause
    exit /b 1
)

echo [1/4] Installation des dependances (libretranslate, pywebview, ctranslate2)...
python -m pip install --upgrade pip
python -m pip install libretranslate pywebview ctranslate2 sentencepiece huggingface_hub stanza
if errorlevel 1 goto :fail

echo.
echo [2/4] Application des correctifs argostranslate (modeles directs es^<-^>fr)...
python patch_argostranslate.py
if errorlevel 1 goto :fail

echo.
echo [3/4] Construction des modeles directs es^<-^>fr (~10-15 min, telechargements)...
python construire_modeles.py
if errorlevel 1 goto :fail

echo.
echo [4/4] Creation du raccourci Bureau...
python cree_raccourci.py
echo.

echo ============================================
echo  Installation terminee !
echo  Double-cliquez sur LibreTranslate.pyw
echo ============================================
pause
exit /b 0

:fail
echo.
echo [ERREUR] Installation interrompue. Consultez les messages ci-dessus.
pause
exit /b 1
