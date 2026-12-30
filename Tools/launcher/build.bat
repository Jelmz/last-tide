@echo off
rem Builds the launcher, the tool that writes patches, and the tests, into Intermediate\launcher. Takes a few seconds.
setlocal
cd /d "%~dp0..\.."
set CSC="C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\Roslyn\csc.exe"
set OUT=Intermediate\launcher
set WPF=C:\Program Files (x86)\Reference Assemblies\Microsoft\Framework\.NETFramework\v4.8
set LIBS=/r:System.Web.Extensions.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll
set LOOK=/r:"%WPF%\PresentationCore.dll" /r:"%WPF%\PresentationFramework.dll" /r:"%WPF%\WindowsBase.dll" /r:"%WPF%\System.Xaml.dll" /r:"%WPF%\UIAutomationTypes.dll" /r:"%WPF%\UIAutomationProvider.dll"
if not exist %OUT% mkdir %OUT%
%CSC% /nologo /utf8output /unsafe /optimize+ /platform:x64 /target:exe /define:MAKE /out:%OUT%\Make.exe %LIBS% %LOOK% Tools\launcher\Core.cs Tools\launcher\Make.cs || exit /b 1
%CSC% /nologo /utf8output /unsafe /optimize+ /platform:x64 /target:exe /out:%OUT%\Tests.exe %LIBS% Tools\launcher\Core.cs Tools\launcher\Make.cs Tools\launcher\Tests.cs || exit /b 1
if not exist Tools\launcher\back.jpg echo no backdrop yet: Tools\launcher\back.jpg& exit /b 1
%CSC% /nologo /utf8output /optimize+ /platform:x64 /target:winexe /out:%OUT%\LastTideLauncher.exe /win32icon:Build\Windows\Application.ico /win32manifest:Tools\launcher\app.manifest %LIBS% %LOOK% ^
 /res:Tools\launcher\back.jpg,back.jpg /res:Import\night\menu\logo.png,logo.png /res:Import\night\menu\logo_wet.png,logo_wet.png /res:Import\night\menu\logo_foam.png,logo_foam.png /res:Import\night\menu\stroke.png,stroke.png ^
 /res:Import\fonts\grenze-gotisch-latin-500-normal.ttf,title.ttf /res:Import\fonts\alegreya-sans-latin-500-normal.ttf,body.ttf /res:Import\fonts\alegreya-sans-latin-700-normal.ttf,bold.ttf ^
 Tools\launcher\Core.cs Tools\launcher\Window.cs || exit /b 1
echo built
