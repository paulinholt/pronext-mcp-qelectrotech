"""Servidor stdio Pronext para instalações do QElectroTech com qet-mcp."""
from collections import defaultdict
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


def carregar_qet():
    default = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "QElectroTech"
    install = Path(os.environ.get("QET_HOME", default))
    source = install / "mcp" / "qet_mcp.py"
    if not source.is_file():
        raise SystemExit(f"Servidor oficial ausente em {source}. Confira QET_HOME e a instalação do QElectroTech.")
    spec = importlib.util.spec_from_file_location("pronext_qet_native", source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


qet = carregar_qet()


def validar_projeto(path):
    project = Path(path).expanduser().resolve()
    if not project.is_file() or project.suffix.lower() not in {".qet", ".qetz"}:
        raise ValueError("Informe um projeto .qet ou .qetz existente.")
    return project


def revisar_identificacao(project):
    """Contagem de símbolos por fólio e localização de etiquetas para revisão."""
    source = validar_projeto(project)
    registros = qet.tool_elements(str(source), limit=sys.maxsize)["elements"]
    por_tag = defaultdict(list)
    sem_tag = []
    for item in registros:
        posicao = {key: item[key] for key in ("folio", "uuid", "name", "x", "y")}
        etiqueta = item["label"].strip()
        if etiqueta:
            por_tag[(item["folio"], etiqueta)].append(posicao)
        else:
            sem_tag.append(posicao)
    repetidas = [{"folio": folio, "etiqueta": tag, "ocorrencias": locais}
                 for (folio, tag), locais in sorted(por_tag.items()) if len(locais) > 1]
    return {"simbolos": len(registros), "sem_etiqueta": sem_tag, "repetidas_no_folio": repetidas}


def publicar_pacote(project, output):
    source = validar_projeto(project)
    target = Path(output).expanduser().resolve()
    if target.suffix.lower() != ".zip":
        raise ValueError("Use a extensão .zip para o pacote.")
    if target.exists():
        raise FileExistsError(f"O pacote já existe em {target}.")
    binary = qet.resolve_binary()
    if not binary:
        raise RuntimeError("Executável QElectroTech indisponível para exportação.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pronext-qet-", dir=target.parent) as tmp:
        root = Path(tmp)
        snapshot = root / ("projeto" + source.suffix.lower())
        shutil.copyfile(source, snapshot)
        report = revisar_identificacao(str(snapshot))
        items = [snapshot]
        for fmt, filename in (("pdf", "esquema.pdf"), ("bom", "materiais.csv")):
            exported = root / filename
            result = qet.tool_export(str(binary), str(snapshot), fmt, str(exported))
            if not result.get("ok") or not exported.is_file():
                detail = result.get("stderr") or result.get("stdout") or result.get("returncode")
                raise RuntimeError(f"Falha ao exportar {filename}: {detail}")
            if fmt == "pdf":
                with exported.open("rb") as stream:
                    if stream.read(5) != b"%PDF-":
                        raise RuntimeError("O exportador retornou um PDF inválido.")
            items.append(exported)
        resumo = qet.tool_project_info(str(snapshot))
        resumo["file"] = source.name
        hashes = {}
        for item in items:
            with item.open("rb") as stream:
                digest = sha256()
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            hashes[item.name] = digest.hexdigest()
        manifesto = {"projeto": resumo, "identificacao": report, "sha256": hashes}
        bundle = root / "entrega.zip"
        with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
            for item in items:
                archive.write(item, item.name)
            archive.writestr("manifesto.json", json.dumps(manifesto, indent=2, ensure_ascii=False))
        # Publicação sem sobrescrita, mesmo se dois clientes escolherem o mesmo nome.
        if os.name == "nt":
            os.rename(bundle, target)
        else:
            os.link(bundle, target)
    return {"arquivo": str(target), "arquivos_incluidos": [*hashes, "manifesto.json"],
            "folios": resumo["folio_count"], "simbolos": report["simbolos"]}


def registrar(name, description, handler, output=False):
    properties = {"project": {"type": "string", "description": "Projeto .qet ou .qetz"}}
    policy = {"read": ("project",)}
    if output:
        properties["output"] = {"type": "string", "description": "Caminho de um novo arquivo .zip"}
        policy["write"] = ("output",)
    entry = {"name": name, "description": description,
             "inputSchema": {"type": "object", "properties": properties,
                             "required": list(properties), "additionalProperties": False},
             "handler": lambda args: handler(**args)}
    qet._DATA_PATHS[name] = policy
    qet._BY_NAME[name] = entry
    qet.TOOLS.append(entry)


qet.SERVER_NAME = "pronext-mcp-qelectrotech"
qet.SERVER_VERSION = "1.0.0"
registrar("pronext_revisar_identificacao", "Localiza símbolos sem etiqueta e etiquetas repetidas no mesmo fólio para revisão.", revisar_identificacao)
registrar("pronext_publicar_pacote", "Entrega o esquema editável, PDF e lista de materiais nativos com manifesto e SHA-256 em um novo ZIP.", publicar_pacote, output=True)

if __name__ == "__main__":
    raise SystemExit(qet.main())
