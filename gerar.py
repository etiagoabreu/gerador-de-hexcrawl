import json
import os
import random
import re
import shutil

# === MAPEAMENTO DAS COORDENADAS ===
COORDENADAS_HEX = {
    1:  ("00","00"),   2:  ("00","-01"),  3:  ("01","00"),   4:  ("01","01"),   5:  ("00","01"),
    6:  ("-01","01"),  7:  ("-01","00"),  8:  ("00","-02"),  9:  ("01","-01"), 10:  ("02","-01"),
    11: ("02","00"),  12: ("02","01"),  13: ("01","02"),  14: ("00","02"),  15: ("-01","02"),
    16: ("-02","01"), 17: ("-02","00"), 18: ("-02","-01"),19: ("-01","-01"),20: ("00","-03"),
    21: ("01","-02"), 22: ("02","-02"), 23: ("03","-01"), 24: ("03","00"),  25: ("03","01"),
    26: ("03","02"),  27: ("02","02"),  28: ("01","03"),  29: ("00","03"),  30: ("-01","03"),
    31: ("-02","02"), 32: ("-03","02"), 33: ("-03","01"), 34: ("-03","00"), 35: ("-03","-01"),
    36: ("-02","-02"),37: ("-01","-02")
}

# Função para gerar o arquivo text-mapper preenchendo empty para hex inexistentes
def gerar_text_mapper_com_empty():
    os.makedirs("Visualizacao-Mapa-Obsidian", exist_ok=True)
    
    linhas_hex = []
    biomas_set = set()
    
    # Percorre todas as coordenadas
    for numero_hex, coords in COORDENADAS_HEX.items():
        arquivo_hex = os.path.join("hexs", f"{numero_hex}.md")
        if os.path.exists(arquivo_hex):
            metadados = carregar_metadados_hex(numero_hex)
            bioma = metadados.get("biomas", "empty")
        else:
            bioma = "empty"
        
        biomas_set.add(bioma)
        linhas_hex.append(f"{coords[0]}{coords[1]} {bioma} \"{numero_hex}|Hex {numero_hex}\"")

    # Monta arquivo text-mapper com ``` no início e no final
    texto = "```text-mapper\n\n"
    for b in biomas_set:
        if b == "empty":
            cor = "#FFFFFF"  # branco para vazio
        elif b.lower() == "floresta":
            cor = "#006600"
        elif b.lower() == "montanha":
            cor = "#993300"
        else:
            cor = "#AAAAAA"  # cor genérica para outros biomas
        texto += f"{b} attributes fill=\"{cor}\"\n"

    texto += "\n" + "\n".join(linhas_hex) + "\n\ninclude gnomeyland.txt\n"
    texto += "```\n"

    caminho_saida = os.path.join("Visualizacao-Mapa-Obsidian", "Mapa.md")
    with open(caminho_saida, "w", encoding="utf-8") as f:
        f.write(texto)

    print(f"Arquivo '{caminho_saida}' criado com sucesso!")


# Função para copiar todos os hex para a pasta Visualizacao-Mapa-Obsidian, preservando .obsidian
def copiar_hex_para_visualizacao():
    pasta_destino = "Visualizacao-Mapa-Obsidian"
    os.makedirs(pasta_destino, exist_ok=True)

    # Limpa a pasta, mas preserva a pasta .obsidian
    for item in os.listdir(pasta_destino):
        caminho_item = os.path.join(pasta_destino, item)
        if item == ".obsidian":
            continue
        if os.path.isfile(caminho_item) or os.path.islink(caminho_item):
            os.remove(caminho_item)
        elif os.path.isdir(caminho_item):
            shutil.rmtree(caminho_item)

    # Copia todos os arquivos .md da pasta hexs
    arquivos_hex = [f for f in os.listdir("hexs") if f.endswith(".md")]
    for arquivo in arquivos_hex:
        origem = os.path.join("hexs", arquivo)
        destino = os.path.join(pasta_destino, arquivo)
        shutil.copy2(origem, destino)  # preserva metadados do arquivo

    print(f"{len(arquivos_hex)} arquivos copiados para '{pasta_destino}' mantendo '.obsidian'.")
    
# Função para gerar o arquivo text-mapper a partir dos hex
def gerar_text_mapper():
    os.makedirs("Visualizacao-Mapa-Obsidian", exist_ok=True)
    arquivos_hex = sorted([f for f in os.listdir("hexs") if f.endswith(".md")], key=lambda x: int(x.replace(".md", "")))
    
    biomas_set = set()
    linhas_hex = []
    for arquivo in arquivos_hex:
        numero = int(arquivo.replace(".md", ""))
        metadados = carregar_metadados_hex(numero)
        bioma = metadados.get("biomas", "desconhecido")
        biomas_set.add(bioma)
        coords = COORDENADAS_HEX.get(numero, ("??", "??"))
        linhas_hex.append(f"{coords[0]}{coords[1]} {bioma} \"{numero}|Hex {numero}\"")

    # Monta arquivo text-mapper com ``` no início e no final
    texto = "```text-mapper\n\n"
    for b in biomas_set:
        cor = "#006600" if b.lower() == "floresta" else "#993300"  # cores exemplo para florestas e montanhas
        texto += f"{b} attributes fill=\"{cor}\"\n"
    texto += "\n" + "\n".join(linhas_hex) + "\n\ninclude gnomeyland.txt\n"
    texto += "```\n"

    caminho_saida = os.path.join("Visualizacao-Mapa-Obsidian", "Mapa.md")
    with open(caminho_saida, "w", encoding="utf-8") as f:
        f.write(texto)

    print(f"Arquivo '{caminho_saida}' criado com sucesso!")
    
    
# ============================================================
# === FUNÇÕES DE DETECÇÃO E CONVERSÃO DE TABELAS (.md/.json)
# ============================================================

def detectar_tipo_tabela(nome_tabela):
    """Detecta se a tabela é .json ou .md (sem precisar passar extensão)."""
    base = nome_tabela.replace(".json", "").replace(".md", "")
    caminho_json = os.path.join("tabelas", base + ".json")
    caminho_md = os.path.join("tabelas", base + ".md")

    if os.path.exists(caminho_json):
        return "json", caminho_json
    elif os.path.exists(caminho_md):
        return "md", caminho_md
    else:
        raise FileNotFoundError(f"Tabela '{base}' não encontrada nem em JSON nem em MD.")

def converter_md_para_json(caminho_md):
    """Converte uma tabela Markdown no formato de dados/resultado em dicionário JSON."""
    with open(caminho_md, "r", encoding="utf-8") as f:
        linhas = f.readlines()

    tabela_json = {}
    for linha in linhas:
        linha = linha.strip()
        if not linha or linha.startswith("| Dado") or linha.startswith("|------"):
            continue

        partes = [p.strip() for p in linha.strip("|").split("|")]
        if len(partes) >= 2:
            chave = partes[0]
            valor = partes[1]
            tabela_json[chave] = valor

    return tabela_json

def carregar_tabela(nome_tabela):
    """Carrega tabela, seja .json ou .md (converte se necessário)."""
    tipo, caminho = detectar_tipo_tabela(nome_tabela)

    if tipo == "json":
        with open(caminho, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    elif tipo == "md":
        return converter_md_para_json(caminho)

# ============================================================
# === FUNÇÕES DE HEXCRAWL
# ============================================================

def carregar_metadados_hex(numero_hex):
    """Lê os metadados do hex específico e retorna um dicionário."""
    caminho = os.path.join("hexs", f"{numero_hex}.md")
    metadados = {}
    if not os.path.exists(caminho):
        return metadados

    with open(caminho, "r", encoding="utf-8") as f:
        conteudo = f.read()

    match = re.search(r"---\n(.*?)\n---", conteudo, re.DOTALL)
    if match:
        yaml_texto = match.group(1)
        for linha in yaml_texto.splitlines():
            if ":" in linha:
                chave, valor = linha.split(":", 1)
                metadados[chave.strip()] = valor.strip()
    return metadados

def rolar_valor_tabela(tabela):
    """Rola recursivamente até encontrar uma string dentro de tabelas aninhadas."""
    while isinstance(tabela, dict):
        chave = random.choice(list(tabela.keys()))
        tabela = tabela[chave]
    return tabela.strip()

def rolar_subtabela_com_metadado(tabela_json, valor_metadado):
    """Rola apenas as opções correspondentes ao valor do metadado."""
    if valor_metadado not in tabela_json:
        raise ValueError(f"Valor do metadado '{valor_metadado}' não existe na tabela.")
    opcoes = tabela_json[valor_metadado]
    return rolar_valor_tabela(opcoes)

def rolar_tabela_com_metadados(nome_tabela, metadados_hex=None):
    """Rola a tabela usando os metadados do hex para guiar subtabelas."""
    if metadados_hex is None:
        metadados_hex = {}

    tabela = carregar_tabela(nome_tabela)
    resultado = rolar_valor_tabela(tabela)

    referencias = re.findall(r"\{([^}]+)\}", resultado)
    for ref in referencias:
        if ref in metadados_hex:
            tabela_sub = carregar_tabela(f"{ref}")
            subresultado = rolar_subtabela_com_metadado(tabela_sub, metadados_hex[ref])
        else:
            subresultado, _ = rolar_tabela_com_metadados(f"{ref}")

        resultado = re.sub(rf"\s*\{{{ref}\}}\s*", f" {subresultado} ", resultado, count=1)

        if ref.lower() == "biomas":
            metadados_hex["biomas"] = subresultado

    return resultado.strip(), metadados_hex

def rolar_hex_com_base(hex_base, hex_novo):
    """Gera um novo hex baseado nos metadados de outro hex existente."""
    metadados_base = carregar_metadados_hex(hex_base)
    nome_arquivo = "1-hex.json"  # Sempre usa o mesmo modelo base
    descricao, metadados = rolar_tabela_com_metadados(nome_arquivo, metadados_base)

    metadados["hex"] = hex_novo
    if hex_novo in COORDENADAS_HEX:
        metadados["coordenadas"] = f"{COORDENADAS_HEX[hex_novo]}"

    return descricao, metadados

def salvar_hex_com_metadados(descricao, metadados):
    """Salva o hex em Markdown com frontmatter YAML."""
    os.makedirs("hexs", exist_ok=True)
    numero_hex = metadados.get('hex', 1)
    caminho_arquivo = os.path.join("hexs", f"{numero_hex}.md")

    # --- trata coordenadas ---
    coord_str = ""
    if 'coordenadas' in metadados:
        coords = metadados['coordenadas']
        if isinstance(coords, str):
            # remove aspas e mantém o formato desejado
            coord_str = coords.strip().replace("'", "")
        elif isinstance(coords, (tuple, list)):
            x, y = coords
            coord_str = f"({x}, {y})"

    # --- gera o YAML manualmente ---
    yaml = "---\n"
    if 'biomas' in metadados:
        yaml += f"biomas: {metadados['biomas']}\n"
    if coord_str:
        yaml += f"coordenadas: {coord_str}\n"
    yaml += f"hex: {numero_hex}\n"
    yaml += "---\n"

    conteudo = f"{yaml}\n# Hex {numero_hex}\n\n**Descrição:** {descricao}\n"

    with open(caminho_arquivo, "w", encoding="utf-8") as f:
        f.write(conteudo)

    print(f"Hex {numero_hex} salvo com metadados YAML (biomas + coordenadas).")

# ============================================================
# === MENU PRINCIPAL
# ============================================================

def menu():
    while True:
        print("\n=== MENU ===")
        print("1 - Rolar: Gerar Hex com base em outro")
        print("2 - Gerar Mapa Visual")
        print("0 - Sair")

        escolha = input("Escolha uma opção: ").strip()

        if escolha == "1":
            hex_base = input("Digite o número do hex base: ").strip()
            hex_novo = input("Digite o número do novo hex: ").strip()
            descricao, metadados = rolar_hex_com_base(hex_base, int(hex_novo))
            print(f"\nDescrição do Hex {hex_novo}: {descricao}")
            salvar_hex_com_metadados(descricao, metadados)
            
        elif escolha == "2":
            copiar_hex_para_visualizacao()
            gerar_text_mapper_com_empty()
    
        elif escolha == "0":
            print("Saindo...")
            break
        else:
            print("Opção inválida, tente novamente.")

if __name__ == "__main__":
    menu()
