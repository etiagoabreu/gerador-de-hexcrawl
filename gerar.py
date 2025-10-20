import json
import os
import random
import re

def carregar_tabela(nome_tabela):
    """Carrega o JSON da tabela dentro da pasta 'tabelas'."""
    caminho = os.path.join("tabelas", nome_tabela)
    with open(caminho, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)

def rodar_tabela(nome_tabela):
    """Roda uma tabela e resolve recursivamente outras tabelas referenciadas."""
    tabela = carregar_tabela(nome_tabela)
    qtd_opcoes = len(tabela)
    resultado_num = random.randint(1, qtd_opcoes)
    resultado = tabela[str(resultado_num)].strip()

    # Encontra todas as referências do tipo {tabelaX}
    referencias = re.findall(r"\{(tabela\d+)\}", resultado)

    # Resolve cada referência na ordem em que aparece
    for ref in referencias:
        subresultado = rodar_tabela(f"{ref}.json").strip()
        resultado = re.sub(rf"\s*\{{{ref}\}}\s*", f" {subresultado} ", resultado, count=1)

    # Limpa espaços extras
    return re.sub(r"\s+", " ", resultado).strip()

def salvar_hex(resultado):
    """Salva o resultado em um arquivo markdown dentro da pasta 'hex'."""
    os.makedirs("hexs", exist_ok=True)

    # Descobre o próximo número de arquivo
    arquivos = [int(f.split(".")[0]) for f in os.listdir("hexs") if f.endswith(".txt") and f.split(".")[0].isdigit()]
    proximo_numero = max(arquivos, default=0) + 1

    caminho_arquivo = os.path.join("hexs", f"{proximo_numero}.txt")

    conteudo = f"# Hex {proximo_numero}\n\n**Descrição:** {resultado}\n"

    with open(caminho_arquivo, "w", encoding="utf-8") as arquivo:
        arquivo.write(conteudo)

    print(f"Hex {proximo_numero} salvo em Markdown")
    
def menu():
    while True:
        print("\n=== MENU ===")
        print("1 - Rodar tabela 1")
        print("0 - Sair")

        escolha = input("Escolha uma opção: ").strip()

        if escolha == "1":
            resultado = rodar_tabela("tabela1.json")
            print(f"Descrição do Hex: {resultado}")
            salvar_hex(resultado)
        elif escolha == "0":
            print("Saindo...")
            break
        else:
            print("Opção inválida, tente novamente.")

if __name__ == "__main__":
    menu()