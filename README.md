# cybersf

[![PyPI](https://img.shields.io/pypi/v/cybersf?color=orange&logo=pypi&logoColor=orange&style=flat-square)](https://pypi.org/project/cybersf/)
[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue?logo=python&style=flat-square)](https://www.python.org/downloads/)
![PyPI - Downloads](https://img.shields.io/pypi/dm/cybersf?style=flat-square)
[![Docker Image Size (tag)](https://img.shields.io/docker/image-size/khulnasoft/cybersf/latest?style=flat-square)](https://hub.docker.com/r/khulnasoft/cybersf)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-organge.svg?logo=git&logoColor=organge&style=flat-square)](http://makeapullrequest.com)
[![Open in Visual Studio Code](https://img.shields.io/badge/VSCode-Open-0098FF?style=flat-square)](https://open.vscode.dev/khulnasoft/cybersf)
[![Twitter Follow](https://img.shields.io/twitter/follow/khulnasoft?color=blue&style=flat-square)](https://twitter.com/khulnasoft)

A Modular Penetration Testing Framework

[![Packages](https://img.shields.io/badge/PACKAGES.md-red?style=flat-square)](https://github.com/khulnasoft/cybersf/blob/main/PACKAGES.md)
[![Changelog](https://img.shields.io/badge/CHANGELOG.md-red?style=flat-square)](https://github.com/khulnasoft/cybersf/blob/main/CHANGELOG.md)

## Install

```bash
pip install cybersf
```

## Update

```bash
pip install --upgrade cybersf
```

## Usage

```bash
usage: cybersf [-h] [-i] [-s]

A Penetration Testing Framework

optional arguments:
  -h, --help     show this help message and exit
  -i, --info     gets cybersf info
  -s, --suggest  suggest a tool
```

## Docker

```bash
docker pull khulnasoft/cybersf
docker run -it khulnasoft/cybersf cybersf
```

## Developing

```bash
git clone https://github.com/khulnasoft/cybersf.git
pip install -e ".[dev]"
```

## License

This software is licensed under the [MIT](https://github.com/khulnasoft/cybersf/blob/main/LICENSE) License.

![Fuck It Ship It](https://img.shields.io/badge/fuck%20it-ship%20it-blue?style=flat-square)

## Tool catalog data

A normalized catalog of 371 security tools is kept at [`cybersf/data/tools_catalog.json`](cybersf/data/tools_catalog.json), with a summary report at [`cybersf/data/tools_catalog.report.json`](cybersf/data/tools_catalog.report.json). A curated view that resolves duplicates and excludes high-risk/abuse entries is at [`cybersf/data/tools_catalog.curated.json`](cybersf/data/tools_catalog.curated.json). A deep-curated view with verified GitHub metadata for targeted variant pairs is at [`cybersf/data/tools_catalog.deep.json`](cybersf/data/tools_catalog.deep.json). These files are bundled with the Python package, so the CLI `catalog` command works after `pip install`.

```bash
python scripts/normalize_tools_catalog.py --input /path/to/raw.json
python scripts/curate_tools_catalog.py --input cybersf/data/tools_catalog.json
python scripts/deep_curate_tools_catalog.py --input cybersf/data/tools_catalog.curated.json
python scripts/validate_tools_catalog.py --input cybersf/data/tools_catalog.deep.json
```

Curated entries carry a `status` of `active` (354), `review` (12), `duplicate` (1), or `excluded` (4); consumers should skip everything except `active`. The deep-curated pass covers four verified repos, fills two versions from GitHub releases (`wifite2` 2.2.5, `netattack2` 1.0), marks three stale repos, and flags `wifite`/`netattack` as superseded (`active` 352, `review` 14).

The interactive CLI includes a read-only `catalog` command to browse/search/filter the curated catalog. It never clones, installs, or executes tools. Slash commands inside the browser: `/query <text>`, `/category <name>`, `/status <active|review|duplicate|excluded|all>`, `/reset`, `/help`. Type `back` to return or `exit` to quit. The catalog file can be overridden with `CYBERSF_CATALOG=/path/to/catalog.json`, e.g. `CYBERSF_CATALOG=cybersf/data/tools_catalog.deep.json cybersf`.

The same catalog is available non-interactively for scripting. `cybersf catalog` alone opens the browser; adding any flag switches to one-shot output:

```bash
cybersf catalog --query sqlmap --format ids
cybersf catalog --category wireless --status active --format json
cybersf catalog --status all --query spammer --limit 10 --format names
cybersf catalog --catalog cybersf/data/tools_catalog.deep.json --query wifite2 --format json
```

Formats are `table` (default), `json` (array of full entries), `ids`, and `names`. `--limit` defaults to all matches. Filtering options are `--query`, `--category`, `--status active|review|duplicate|excluded|all`, `--catalog`, and `--limit`.

See the report JSON files for data-quality flags, verification dates, and deduplication notes.
