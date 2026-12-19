@echo off
cd /d "%~dp0"
python ..\tools\render_mindmap.py mindmap_v2.json --out build --tracks-dir ..\..\tracks --check
if errorlevel 1 exit /b 1
python ..\tools\render_mindmap_3d.py mindmap_v2.json --out build --tracks-dir ..\..\tracks --check
