"""Teste de integração independente com o cliente do SDK MCP e o QET instalado."""
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def testar(pasta):
    server = Path(__file__).with_name("server.py").resolve()
    env = dict(os.environ, QET_MCP_WORKSPACE=str(pasta), QET_ENABLE_SCRIPTING="1")
    config = StdioServerParameters(command=sys.executable, args=["-X", "utf8", str(server)], env=env)
    async with stdio_client(config) as (r, w), ClientSession(r, w) as session:
        info = await session.initialize()
        assert info.server_info.name == "pronext-mcp-qelectrotech"
        nomes = [t.name for t in (await session.list_tools()).tools]
        assert len(nomes) == len(set(nomes)) and "pronext_publicar_pacote" in nomes

        async def chamar(nome, **argumentos):
            reply = await session.call_tool(nome, argumentos)
            assert not reply.is_error, (nome, reply.content)
            result = json.loads(reply.content[0].text)
            assert result.get("ok", True), (nome, result)
            return result

        origem, projeto, entrega = (pasta / n for n in ("aula.qet", "circuito.qet", "entrega.zip"))
        await chamar("qet_project_new", output=str(origem), title="Pronext", folios=["Sinalização"])
        simbolo = "common://10_electric/10_allpole/380_signaling_operating/11_optical_signaling/lampe_clignotante.elmt"
        ops = [{"op": "add_element", "folio": 0, "path": simbolo, "x": x, "y": 100, "id": alias}
               for x, alias in ((100, "a"), (220, "b"))]
        ops.extend({"op": "set_label", "folio": 0, "element": ref, "label": "H1"} for ref in ("$a", "$b"))
        ops.append({"op": "add_conductor", "folio": 0, "from": "$a", "from_terminal": 0,
                    "to": "$b", "to_terminal": 0})
        await chamar("qet_edit", project=str(origem), output=str(projeto), operations=ops)
        dados = await chamar("qet_project_info", path=str(projeto))
        assert (dados["element_count"], dados["conductor_count"]) == (2, 1), dados
        revisao = await chamar("pronext_revisar_identificacao", project=str(projeto))
        assert revisao["repetidas_no_folio"][0]["etiqueta"] == "H1", revisao
        await chamar("pronext_publicar_pacote", project=str(projeto), output=str(entrega))
        with ZipFile(entrega) as z:
            manifesto = json.loads(z.read("manifesto.json"))
            assert z.read("projeto.qet") == projeto.read_bytes()
            assert z.read("esquema.pdf").startswith(b"%PDF")
            assert b"H1" in z.read("materiais.csv")
            for nome, digest in manifesto["sha256"].items():
                assert sha256(z.read(nome)).hexdigest() == digest
        for caminho in [entrega, pasta.parent / "fora-do-workspace.zip"]:
            resposta = await session.call_tool("pronext_publicar_pacote", {"project": str(projeto), "output": str(caminho)})
            assert resposta.is_error
        print(f"{len(nomes)} ferramentas. Verificados 2 símbolos, 1 condutor, etiquetas, PDF, materiais, hashes e bloqueios de destino.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(testar(Path(tmp)))
