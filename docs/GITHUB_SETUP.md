# Publicar DunaWeb en GitHub

Requisito: [GitHub CLI](https://cli.github.com/) autenticado.

```powershell
gh auth login
cd C:\Duna\DunaWeb
gh repo create DunaWeb --public --source=. --remote=origin --description "WebApp Style DunaSoft + réplica Supabase local + sync DBF"
git push -u origin main
```

Si el repo ya existe en tu cuenta:

```powershell
git remote add origin https://github.com/TU_USUARIO/DunaWeb.git
git branch -M main
git push -u origin main
```

Repositorio portable gh (si no tienes gh instalado globalmente):

```powershell
$gh = "$env:TEMP\gh-cli\bin\gh.exe"
& $gh auth login
& $gh repo create DunaWeb --public --source=. --remote=origin --push
```
