@echo off
setlocal
cd /d "%~dp0"

if not exist build mkdir build

echo === Building Ukrainian monograph (de_philosophia_ab_initio_ua) ===
pdflatex -interaction=nonstopmode -output-directory=build monograph_ua/de_philosophia_ab_initio_ua.tex
if errorlevel 1 goto :err
bibtex build/de_philosophia_ab_initio_ua
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build monograph_ua/de_philosophia_ab_initio_ua.tex
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build monograph_ua/de_philosophia_ab_initio_ua.tex
if errorlevel 1 goto :err

echo.
echo === Building English monograph (de_philosophia_ab_initio_en) ===
pdflatex -interaction=nonstopmode -output-directory=build monograph_en/de_philosophia_ab_initio_en.tex
if errorlevel 1 goto :err
bibtex build/de_philosophia_ab_initio_en
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build monograph_en/de_philosophia_ab_initio_en.tex
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build monograph_en/de_philosophia_ab_initio_en.tex
if errorlevel 1 goto :err

echo.
echo === Building Ukrainian glossary (h1_glossary_core_ua) ===
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_ua.tex
if errorlevel 1 goto :err
bibtex build/h1_glossary_core_ua
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_ua.tex
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_ua.tex
if errorlevel 1 goto :err

echo.
echo === Building English glossary (h1_glossary_core_en) ===
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_en.tex
if errorlevel 1 goto :err
bibtex build/h1_glossary_core_en
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_en.tex
if errorlevel 1 goto :err
pdflatex -interaction=nonstopmode -output-directory=build glossary/h1_glossary_core_en.tex
if errorlevel 1 goto :err

echo.
echo === Done! PDFs are in build\ ===
exit /b 0

:err
echo.
echo [ERROR] Build failed. Check if target PDF is open in a viewer or inspect build\*.log.
exit /b 1
