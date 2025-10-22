import json
import os
import random
import re

# === MAPEAMENTO DAS COORDENADAS ===
COORDENADAS_HEX = {
    1:  (0, 0),  2:  (1, 0),  3:  (0, -1),  4:  (-1, -1), 5:  (-1, 0),
    6:  (-1, 1), 7:  (0, 1),  8:  (2, 0),  9:  (1, -1), 10: (1, -2),
    11: (0, -2), 12: (-1, -2), 13: (-1, -1), 14: (-2, 0), 15: (-1, 0),
    16: (-1, 1), 17: (0, 2),  18: (0, 1),  19: (1, 1),  20: (3, 0),
    21: (2, 1),  22: (2, 2),  23: (1, 2),  24: (0, -3), 25: (1, -3),
    26: (2, -2), 27: (2, -1), 28: (2, 0),  29: (-3, 0), 30: (-2, 1),
    31: (-2, 2), 32: (-2, 3), 33: (-1, 2), 34: (0, 3),  35: (1, 3),
    36: (2, 3),  37: (2, 2)
}

def carregar_tabela(nome_tabela):
    """Carrega o JSON da tabela dentro da pasta 'tabelas'."""
    caminho = os.path.join("tabelas", nome_tabela)
    with open(caminho, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)

def carregar_metadados_hex(numero_hex):
    """Lê os metadados do hex específico e retorna um dicionário."""
    caminho = os.path.join("hexs", f"{numero_hex}.md")
    metadados = {}
    if not os.path.exists(caminho):
        return metadados  # Se não existir, retorna vazio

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
            tabela_sub = carregar_tabela(f"{ref}.json")
            subresultado = rolar_subtabela_com_metadado(tabela_sub, metadados_hex[ref])
        else:
            # Sorteia normalmente se não existir metadado
            subresultado, _ = rolar_tabela_com_metadados(f"{ref}.json")

        resultado = re.sub(rf"\s*\{{{ref}\}}\s*", f" {subresultado} ", resultado, count=1)

        # Se a tabela é "biomas", salva o metadado explicitamente
        if ref.lower() == "biomas":
            metadados_hex['biomas'] = subresultado

    return resultado.strip(), metadados_hex

def rolar_hex_com_base(hex_base, hex_novo):
    """Gera um novo hex baseado nos metadados de outro hex existente."""
    metadados_base = carregar_metadados_hex(hex_base)
    nome_arquivo = "1-hex.json"  # Sempre usa o mesmo modelo base
    descricao, metadados = rolar_tabela_com_metadados(nome_arquivo, metadados_base)

    # Adiciona metadados principais
    metadados['hex'] = hex_novo
    if hex_novo in COORDENADAS_HEX:
        metadados['coordenadas'] = f"{COORDENADAS_HEX[hex_novo]}"

    return descricao, metadados

def salvar_hex_com_metadados(descricao, metadados):
    """Salva o hex em Markdown com frontmatter YAML."""
    os.makedirs("hexs", exist_ok=True)
    numero_hex = metadados.get('hex', 1)
    caminho_arquivo = os.path.join("hexs", f"{numero_hex}.md")

    yaml = "---\n"
    if 'biomas' in metadados:
        yaml += f"biomas: {metadados['biomas']}\n"
    if 'coordenadas' in metadados:
        yaml += f"coordenadas: {metadados['coordenadas']}\n"
    yaml += f"hex: {numero_hex}\n"
    yaml += "---\n"

    conteudo = f"{yaml}\n# Hex {numero_hex}\n\n**Descrição:** {descricao}\n"

    with open(caminho_arquivo, "w", encoding="utf-8") as f:
        f.write(conteudo)

    print(f"Hex {numero_hex} salvo com metadados YAML (biomas + coordenadas).")

def menu():
    while True:
        print("\n=== MENU ===")
        print("1 - Rolar: Gerar Hex com base em outro")
        print("0 - Sair")

        escolha = input("Escolha uma opção: ").strip()

        if escolha == "1":
            hex_base = input("Digite o número do hex base: ").strip()
            hex_novo = input("Digite o número do novo hex: ").strip()
            descricao, metadados = rolar_hex_com_base(hex_base, int(hex_novo))
            print(f"\nDescrição do Hex {hex_novo}: {descricao}")
            salvar_hex_com_metadados(descricao, metadados)
        elif escolha == "0":
            print("Saindo...")
            break
        else:
            print("Opção inválida, tente novamente.")

if __name__ == "__main__":
    menu()