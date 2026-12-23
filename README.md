# ⚡ Turbina

Central para otimizar, limpar, reparar e preparar computadores com **Windows 10 e 11**, feita em
Python (PySide6). Criado por **Joabe Alves**.

[![Compilar e publicar](https://github.com/Joabeflix/Turbina/actions/workflows/build.yml/badge.svg)](https://github.com/Joabeflix/Turbina/actions/workflows/build.yml)
[![Última versão](https://img.shields.io/github/v/release/Joabeflix/Turbina)](https://github.com/Joabeflix/Turbina/releases/latest)

![Tela de ferramentas do Turbina](docs/tools.png)

## Baixar

**[⬇ Turbina.exe (última versão)](https://github.com/Joabeflix/Turbina/releases/latest/download/Turbina.exe)**
— não precisa instalar Python.

O executável não tem assinatura digital, então o SmartScreen ou o antivírus podem alertar. No
SmartScreen, use **Mais informações → Executar assim mesmo**. Para conferir o arquivo, compare o
resultado de `Get-FileHash Turbina.exe` com o `Turbina.exe.sha256` publicado na mesma versão.

## O que ele faz

| Área | Recursos |
| --- | --- |
| Visão geral | Nota de saúde do PC, uso de CPU/memória/disco e sugestões do que resolver |
| Otimizações | Ajustes de privacidade, anúncios, IA, Explorador, desempenho, jogos, Edge e serviços, com perfis (recomendado, gamer, privacidade, PC fraco, trabalho) |
| Programas | Instalar, atualizar e desinstalar pelo winget ou pelo site oficial (Chrome, AnyDesk, WinRAR e muitos outros), com kits prontos |
| Pacote Office | Instalação pela ferramenta oficial da Microsoft, escolhendo versão, idioma e aplicativos |
| Bloatware | Remove apps de fábrica instalados no PC |
| Limpeza | Temporários, caches, despejos de erro e Lixeira |
| Inicialização | Liga e desliga o que abre junto com o Windows |
| Rede e DNS | Troca de DNS, teste de velocidade e correções de conexão |
| Ferramentas | SFC, DISM, CHKDSK, reset do Windows Update, backup de drivers e atalhos do sistema |
| Licenças | Status da ativação e ativação oficial do Windows/Office pela licença instalada ou por sua própria chave |
| Meus scripts | Executa seus `.bat`, `.cmd`, `.ps1` e `.reg`, com pré-visualização |
| Histórico | Desfaz o que o Turbina alterou |

## Segurança

- Ponto de restauração oferecido antes de aplicar ajustes.
- Cada ajuste guarda o valor anterior e pode ser revertido.
- Ajustes são classificados em **recomendado**, **opcional** e **avançado**; os perfis nunca marcam
  itens avançados.
- Ficaram de fora ajustes que enfraquecem o Windows sem ganho real, como desativar SmartScreen,
  UAC, proteção LSA ou as cópias de sombra (VSS).
- O Turbina não inclui ativadores: Windows e Office precisam de licença válida.
- Se um usuário comum elevar com a conta de outro administrador, os ajustes do usuário atual
  (`HKCU`) valem para a conta do administrador.

## Rodar pelo código

Com o [Python 3.12+](https://www.python.org) instalado, dê dois cliques em `Turbina.bat`. Na primeira
vez ele cria o ambiente virtual e instala as dependências.

## Compilar o .exe

Dê dois cliques em `compilar.bat`. Ele instala as dependências, roda os testes, gera
`dist\Turbina.exe` e confere se o executável abre.

## Publicar uma nova versão

```bat
publicar.bat 1.1.0
```

O script roda os testes, mostra as alterações e pede confirmação; depois atualiza a versão, faz o
commit, cria a tag `v1.1.0` e envia tudo. O [GitHub Actions](.github/workflows/build.yml) compila o
`Turbina.exe` e o publica em [Releases](https://github.com/Joabeflix/Turbina/releases). É preciso ter
o Git com permissão de escrita no repositório; com o [GitHub CLI](https://cli.github.com) o script
também acompanha a compilação até o fim.

O executável não é salvo no histórico do Git: cada versão fica anexada à sua release.

## Organização

```text
turbina/core/    regras: registro, serviços, limpeza, winget, Office...
turbina/data/    catálogos de ajustes, programas, bloatware e ferramentas
turbina/ui/      interface PySide6
tests/           testes automatizados (python -m unittest discover -s tests -t .)
scripts/         seus scripts (no .exe, use a pasta "scripts" ao lado dele)
```

Para incluir um programa ou um ajuste, acrescente um item em `turbina/data/apps.py` ou
`turbina/data/tweaks.py`.

## Créditos

- [AFaustini/OtimizeWindows](https://github.com/AFaustini/OtimizeWindows) (GPL-3.0): ideia e base dos ajustes.
- [ChrisTitusTech/winutil](https://github.com/ChrisTitusTech/winutil) (MIT): referência de ajustes e boas práticas.
- [Raphire/Win11Debloat](https://github.com/Raphire/Win11Debloat) (MIT): referência da lista de bloatware.

## Licença

[GPL-3.0](LICENSE). Use por sua conta e risco.
