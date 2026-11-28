# pronext-mcp-qelectrotech

Servidor MCP stdio para criar, editar, revisar e entregar esquemas QElectroTech. Na instalação testada, ele oferece 42 ferramentas do servidor oficial do editor e duas ferramentas Pronext. O processo carrega o módulo que acompanha a versão instalada. Os outros repositórios pesquisados serviram de referências de funcionalidade.

## Executar

Requer Python 3.11 ou superior e uma instalação do QElectroTech com `mcp/qet_mcp.py`. A versão testada no Windows foi a **0.200.1-dev**. O servidor usa apenas a biblioteca padrão de Python. Em uma instalação fora de `%ProgramFiles%\QElectroTech`, defina `QET_HOME` para o diretório que contém `bin` e `mcp`.

Para um cliente MCP stdio, use o nome `pronext-mcp-qelectrotech`, o caminho do interpretador Python como comando e três argumentos separados: `-X`, `utf8` e o caminho absoluto de `server.py`. Em `QET_MCP_WORKSPACE`, indique as pastas de desenhos separadas por ponto e vírgula no Windows. O padrão é a pasta de trabalho do processo. Para habilitar a criação e a edição pelo mecanismo de scripts do QElectroTech, configure `QET_ENABLE_SCRIPTING=1` no ambiente do servidor. O controle de uma janela aberta também depende da opção de modo ao vivo no editor.

Comandos locais para conferir a instalação, a partir desta pasta:

```powershell
python -X utf8 .\server.py --list
python -X utf8 .\server.py --call qet_about
```

## Trabalhar com um desenho

| Ação | Ferramenta | Resultado |
|---|---|---|
| Criar projeto e fólios | `qet_project_new` | Arquivo nativo gravado e relido pelo editor |
| Encontrar símbolo e ver terminais | `qet_element_search`, `qet_element_info` | Caminhos de biblioteca e pontos de conexão |
| Adicionar, identificar e ligar símbolos | `qet_edit` | Novo arquivo e diferenças em relação à origem |
| Conferir projeto e conectividade | `qet_project_info`, `qet_check`, `qet_continuity` | Inventário por fólio e resultados de cada verificação |
| Revisar identificação | `pronext_revisar_identificacao` | Símbolos com etiqueta de dados vazia e etiquetas literais iguais no mesmo fólio, com UUID e posição |
| Exportar | `qet_export` | PDF, imagens e listas conforme formatos da instalação |
| Preparar entrega | `pronext_publicar_pacote` | ZIP novo com cópia do projeto, PDF nativo, CSV de materiais e manifesto JSON com contagens, revisão de etiquetas e hashes SHA-256 |

A revisão lê o campo de etiqueta do símbolo. Visuais auxiliares sem etiqueta e representações repetidas de um dispositivo podem ser intencionais. O operador avalia esses apontamentos. Na leitura e nos relatórios os fólios começam em 1. Nas operações de edição do QET, o índice numérico do fólio começa em 0.

O pacote recebe `project` (arquivo `.qet` ou `.qetz`) e `output` (novo `.zip`). A publicação usa uma cópia temporária do projeto e conclui a gravação no diretório de destino após reunir os quatro arquivos. Para transferir projetos com dependências externas, confira se os recursos necessários estão incorporados ao desenho.

## Teste de integração

O teste exige o cliente Python `mcp==2.3.0`, além dos requisitos do servidor.

```powershell
python -X utf8 .\test_stdio.py
```

O teste negocia a sessão stdio, cria um fólio com o QElectroTech, coloca dois símbolos da coleção instalada, cria um condutor, relê o circuito, detecta duas ocorrências da etiqueta H1 e publica o ZIP. Verifica a lista de materiais, a assinatura PDF, a igualdade byte a byte da fonte, os hashes e a recusa de um destino já existente ou fora da pasta permitida. O teste habilita scripting somente no ambiente do processo filho. O cenário exercita `.qet` e execução do editor em segundo plano.

Uma verificação adicional com `server.py --call` criou e releu um `.qetz` com um fólio e publicou seu pacote. A consulta `qet_live_status` informou que naquele momento o QElectroTech estava fechado. A validação de edição e exportação foi feita pelo executável em segundo plano.

## Pesquisa no GitHub

Foram consultadas as implementações nos commits abaixo, além dos READMEs. Os três primeiros orientaram as funções entregues. O servidor oficial é a dependência de execução. As duas extensões Pronext foram escritas para este pacote.

| Implementação verificada | Recurso estudado e decisão | Licença identificada |
|---|---|---|
| [QElectroTech oficial](https://github.com/qelectrotech/qelectrotech-source-mirror/blob/40b4a3b05886366b9dd568267d33221a06629dc1/misc/qet-mcp/qet_mcp.py) | Despacho stdio, política de caminhos, edição com releitura e exportação. As ferramentas oficiais são carregadas da instalação local. | GPL-2.0-or-later no arquivo do servidor |
| [jolinjo/qet-mcp](https://github.com/jolinjo/qet-mcp/blob/e4c66c3fbea71dc9b4ea31beeb92ddc3966260bc/server.py) | Auditoria de identificação e consulta de materiais por fólio. A revisão Pronext informa ocorrência, fólio, símbolo e posição. | README declara licença pendente e uso pessoal. Código ausente do pacote Pronext. |
| [Gridline](https://github.com/gridsociety/gridline/blob/6078a19c4a8f13708abb92fd3d373e922a9ff54c/src/qelectrotech_mcp/server.py) | Servidor FastMCP para esquema editável, BOM, validação e representação gráfica. O pacote Pronext reúne editável, PDF e materiais em um arquivo verificável. | Sem licença geral identificada na revisão. Código ausente do pacote Pronext. |
| [Generador de P&ID](https://github.com/AugustoAscencio/Generador-de-P-ID/blob/248a91a934c1ade3889e4011302be1aad736ae02/src/qetgen/mcp_server/sdk_server.py) | Despacho por sessão e composição paramétrica de símbolos/conexões. O fluxo testado usa operações em lote do editor e sua coleção instalada. | MIT |
| [DPTechDraw / qet-ai](https://github.com/dapfromcanada/DPTechDraw/blob/977e5d122cf45fc2a7307c21c5173b8c2295b88f/qet-ai/qet_mcp/server.py) | Revisão e emissão de desenhos. A entrega Pronext identifica a cópia emitida pelo hash dos arquivos. | Arquivo LICENSE na raiz com texto GPL v2 |
