# Builds the one-dir Windows bundle with PyInstaller.
$env:PYTHONPATH = "src"
& $HOME\anaconda3\envs\SolutionSpacy\python.exe -m PyInstaller packaging/app.spec --noconfirm --distpath dist --workpath build
