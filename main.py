from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException
import time
import os
import unicodedata
import re
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime

# =====================================================
# LEITURA DOS DADOS DO USUÁRIO
# =====================================================


def formatar_data(data):
    try:
        return datetime.strptime(data, "%Y-%m-%d").strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        return ""

def limpar_telefone(telefone):
    numeros = re.sub(r'\D', '', telefone)

    if numeros.startswith('0'):
        numeros = numeros[1:]

    if len(numeros) == 11 and numeros[2] == '9':
        numeros = numeros[:2] + numeros[3:]

    return numeros


def normalizar(texto):
    """
    Remove acentos, espaços extras e padroniza para minúsculas.
    """
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ASCII", "ignore").decode("ASCII")
    texto = texto.lower().strip()
    return " ".join(texto.split())

def verificar_erro_validacao(driver):
    try:
        alerta = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".alert.alert-danger"))
        )
        erros = alerta.find_elements(By.TAG_NAME, "li")
        if erros:
            print("\n Erros de validação detectados:")
            for i, erro in enumerate(erros, start=1):
                print(f"  {i}. {erro.text.strip()}")
            return True
        return False
    except TimeoutException:
        return False
    
def verificar_erro_usuario_duplicado(driver):
    try:
        alerta = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".alert.alert-danger"))
        )
        erros = alerta.find_elements(By.TAG_NAME, "li")
        for erro in erros:
            texto = erro.text.strip().lower()
            if "usuário já está sendo utilizado" in texto or "user already in use" in texto:
                return True
        return False
    except TimeoutException:
        return False


def ler_usuario():

    print("=" * 60)
    print("Cole os dados do usuário abaixo.")
    print("Quando terminar, pressione ENTER duas vezes.")
    print("=" * 60)

    linhas = []
    linhas_vazias = 0

    while True:

        linha = input()

        if linha.strip() == "":
            linhas_vazias += 1

            if linhas_vazias == 2:
                break

            continue

        linhas_vazias = 0
        linhas.append(linha)

    dados = {
        "nome": "",
        "email": "",
        "telefone": "",
        "idvolvocpf": "",
        "gestor": "",
        "emailgestor": "",
        "dataadmissao": "",
        "setor": "",
        "cargoanterior": "",
        "datamudancacargo": ""
    }

    for linha in linhas:

        if ":" not in linha:
            continue

        chave, valor = linha.split(":", 1)

        chave = normalizar(chave)
        valor = valor.strip()

        # ==========================
        # Nome
        # ==========================
        if chave in (
            "nome",
            "nome completo",
            "full name",
            "nombre completo",
            "nombre"
        ):
            dados["nome"] = valor

        # ==========================
        # Email
        # ==========================
        elif chave in (
            "email",
            "e-mail",
            "correo electrónico",
            "correo electronico",
        ):
            dados["email"] = valor

        # ==========================
        # Telefone
        # ==========================
        elif chave in (
            "telefone",
            "Telefone",
            "celular",
            "phone",
            "numero"
        ):
            dados["telefone"] = valor

        # ==========================
        # CPF / ID Volvo
        # ==========================
        elif chave in (
            "id volvo/cpf",
            "volvo id",
            "id volvo",
            "cpf",
            "cpf/id volvo"
        ):
            dados["idvolvocpf"] = valor

        # ==========================
        # Gestor
        # ==========================
        elif chave in (
            "gestor",
            "nome do gestor",
            "gestor imediato",
            "manager",
            "Jefe inmediato",
            "supervisor",
            "Jefe",
            "supervisor imediato"
        ):
            dados["gestor"] = valor

        # ==========================
        # Email Gestor
        # ==========================
        elif chave in (
            "email do gestor",
            "e-mail do gestor",
            "email gestor",
            "e-mail gestor",
            "email manager",
            "manager email"
        ):
            dados["emailgestor"] = valor

        # ==========================
        # Data Admissão
        # ==========================
        elif chave in (
            "data admissao",
            "data de admissao",
            "admissao",
            "data admission"
        ):
            dados["dataadmissao"] = valor

        # ==========================
        # Setor
        # ==========================
        elif chave in (
            "setor",
            "departamento",
            "area"
        ):
            dados["setor"] = valor

        # ==========================
        # Cargo Anterior
        # ==========================
        elif chave in (
            "cargo anterior",
            "Cargo anterior (se houver)",
            "cargo anterior (se houver)",
            "cargo antigo",
            "antigo",
            "cargoantigo"
        ):
            dados["cargoanterior"] = valor

        # ==========================
        # Data de Mudança de Cargo
        # ==========================
        elif chave in (
            "data de mudanca de cargo",
            "Data da mudanca de cargo (se houver)",
            "Data da mudança de cargo (se houver)",
            "data de mudança de cargo",
            "mudanca de cargo"
        ):
            dados["datamudancacargo"] = valor

    return dados


# ==========================
# Recebe os dados
# ==========================

dados = ler_usuario()

nome = normalizar(dados["nome"])
email = normalizar(dados["email"])
telefonelimpo = limpar_telefone(dados["telefone"])
idvolvocpf = normalizar(dados["idvolvocpf"])
gestor = normalizar(dados["gestor"])
emailgestor = normalizar(dados["emailgestor"])
dataadmissao = formatar_data(dados["dataadmissao"])
setor = normalizar(dados["setor"])
cargoanterior = dados["cargoanterior"]
datamudancacargo = formatar_data(dados["datamudancacargo"])


print("\n===== DADOS LIDOS =====")
print(f"Nome: {nome}")
print(f"Email: {email}")
print(f"Telefone: {telefonelimpo}")
print(f"CPF/ID Volvo: {idvolvocpf}")
print(f"Gestor: {gestor}")
print(f"E-mail Gestor: {emailgestor}")
print(f"Data Admissão: {dataadmissao}")
print(f"Setor: {setor}")
print(f"Cargo Anterior: {cargoanterior}")
print(f"Data Mudança de Cargo: {datamudancacargo}")
print("=======================\n")


senha_usuario = "Volvo!123" #Senha temporária padrão

# =====================================================
# Geração automática do usuário
# =====================================================

partes_nome = nome.strip().split()

if not partes_nome:
    raise ValueError("O nome não pode estar vazio.")

usuario_sugerido = normalizar(".".join(parte.lower() for parte in partes_nome))

print(f"\nUsuário sugerido: {usuario_sugerido}")

usar_sugerido = input("Deseja utilizar este usuário? (s/n): ").strip().lower()

if usar_sugerido in ("", "s", "sim"):
    usuario = usuario_sugerido
else:
    usuario = input("Digite o nome de usuário desejado: ").strip()

print(f"Usuário escolhido: {usuario}\n")
# =====================================================
# Tipo de usuário -> cargo (Select2) e nível (árvore)
# =====================================================

PRIVATE_IMPORTERS = {
    "0": "PRIVATE IMPORTER",        # PIS genérico (sem país específico)
    "1": "Bolivia",
    "2": "Colômbia Trucks",
    "3": "Costa Rica",
    "4": "Cuba",
    "5": "El Salvador",
    "6": "Equador",
    "7": "Guatemala",
    "8": "Guyana",
    "9": "Honduras",
    "10": "Jamaica",
    "11": "Nicaragua",
    "12": "Panama",
    "13": "Paraguai",
    "14": "República Dominicana",
    "15": "Uruguai",
}

MARKET_COMPANIES = {
    # opção: (cargo, nível na árvore)
    "1": ("ARG - Colaborador Volvo Argentina", "ARGENTINA"),
    "2": ("CHI - Colaborador Volvo Chile", "CHILE"),
    "3": ("MEX - Colaborador Volvo Mexico", "MÉXICO"),
    "4": ("PER - Colaborador Volvo Peru", "PERU"),
    "5": ("COL - Colaborador Volvo Colômbia Bus", "COLÔMBIA BUS"),
}


def escolher(pergunta, opcoes):
    """Repete a pergunta até receber uma opção válida."""
    while True:
        resposta = input(pergunta).strip()
        if resposta in opcoes:
            return resposta
        print("❌ Opção inválida. Tente novamente.")


print("Escolha o tipo de usuário:")
print("1 - Colaborador Volvo Brasil")
print("2 - Colaborador Volvo Private Importers")
print("3 - Colaborador Volvo Market Company")
tipo = escolher("Tipo de usuário: ", ("1", "2", "3"))

if tipo == "1":
    cargo = "BRA - Colaborador Volvo Brasil"
    nivel = "Volvo Fábrica"

elif tipo == "2":
    print("\nQual o PI?")
    for codigo, pais in PRIVATE_IMPORTERS.items():
        rotulo = "PIS genérico (sem país)" if codigo == "0" else pais
        print(f"{codigo} - {rotulo}")
    PI = escolher("Qual o PI?: ", PRIVATE_IMPORTERS)
    cargo = "PIS - Colaborador Volvo Private Importers"
    nivel = PRIVATE_IMPORTERS[PI]

else:
    print("\nQual o MC?")
    for codigo, (_, pais) in MARKET_COMPANIES.items():
        print(f"{codigo} - {pais}")
    MC = escolher("Qual o MC?: ", MARKET_COMPANIES)
    cargo, nivel = MARKET_COMPANIES[MC]

print(f"\nCargo: {cargo}")
print(f"Nível: {nivel}\n")




# ==========================
# Função para preencher campos
# ==========================
def preencher_campo_visivel(driver, by, locator, texto):
    campos = driver.find_elements(by, locator)

    print(f"\nLocalizador: {locator}")
    print("Quantidade encontrada:", len(campos))

    for i, campo in enumerate(campos):
        print(
            i,
            campo.tag_name,
            campo.is_displayed(),
            campo.is_enabled()
        )

    for campo in campos:
        if campo.is_displayed() and campo.is_enabled():
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)

            # Fecha qualquer date picker aberto antes de interagir com o campo
            driver.execute_script("document.body.click();")

            # Seta o valor direto via JS, sem precisar clicar (evita o calendário sobreposto)
            driver.execute_script("""
                const campo = arguments[0];
                const valor = arguments[1];
                const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
                    window.HTMLInputElement.prototype, 'value'
                ).set;
                nativeInputValueSetter.call(campo, valor);
                campo.dispatchEvent(new Event('input', { bubbles: true }));
                campo.dispatchEvent(new Event('change', { bubbles: true }));
            """, campo, texto)

            # Garante que nenhum calendário tenha aberto por causa do evento disparado
            driver.execute_script("document.body.click();")
            return

    raise Exception(f"Nenhum campo visível encontrado: {locator}")

# ==========================
#Listas
# ==========================

def selecionar_opcao_visivel(driver, by, locator, texto_opcao):
    # Abre o Select2
    select = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((by, locator))
    )
    select.click()

    # Campo de pesquisa
    busca = WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "input.select2-search__field")
        )
    )

    busca.clear()
    busca.send_keys(texto_opcao)

    # Aguarda a opção aparecer
    opcao = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable(
            (
                By.XPATH,
                f"//li[contains(@class,'select2-results__option') and normalize-space()='{texto_opcao}']"
            )
        )
    )

    opcao.click()


# ==========================
# Árvore de nível (vue-treeselect)
# ==========================

def selecionar_nivel(driver, texto_nivel):
    """
    Seleciona o nível/país no campo vue-treeselect.
    O campo só é liberado depois que o cargo é escolhido.
    """
    alvo = normalizar(texto_nivel)

    def campo_liberado(d):
        for campo in d.find_elements(By.CSS_SELECTOR, ".vue-treeselect"):
            classes = campo.get_attribute("class") or ""
            if campo.is_displayed() and "vue-treeselect--disabled" not in classes:
                return campo
        return False

    container = WebDriverWait(driver, 20).until(campo_liberado)
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", container)

    # Abre a árvore e digita na busca
    container.find_element(By.CSS_SELECTOR, ".vue-treeselect__control").click()
    entrada = container.find_element(By.CSS_SELECTOR, "input.vue-treeselect__input")
    entrada.send_keys(texto_nivel)

    # Procura o item com o texto exato (ignora maiúsculas, acentos e espaços)
    def item_exato(d):
        for label in d.find_elements(By.CSS_SELECTOR, ".vue-treeselect__label"):
            if label.is_displayed() and normalizar(label.text) == alvo:
                return label
        return False

    try:
        label = WebDriverWait(driver, 15).until(item_exato)
    except TimeoutException:
        raise Exception(f"Nível não encontrado na árvore: {texto_nivel}")

    driver.execute_script("arguments[0].scrollIntoView({block:'nearest'});", label)
    try:
        label.click()
    except Exception:
        driver.execute_script("arguments[0].click();", label)

    print(f"✅ Nível selecionado: {texto_nivel}")

# ==========================
# Dados Exemplo Para Teste
# ==========================

#idvolvocpf = "12345678901"
#nome = "Joao Silva"
#email = "joao.silva@example.com"
#usuario = "joao.silva"
#gestor = "Joana Smith"
#emailgestor = "joanasmith@example.com"
#tipo = 1  # 1 - volvo, 2 - outro
#senha_usuario = "Volvo!123"
#telefone = "(41) 99999-9999"
#dataadmissao = "01/01/2020"
#setor = "Setor 1"

load_dotenv(dotenv_path=Path(__file__).parent / ".env")
print(os.getcwd())

usuarioadm = os.getenv("usuarioadm")
senha = os.getenv("senha")

if not usuarioadm:
    raise EnvironmentError("❌ Credencial ausente: 'usuarioadm' não definida no .env")
if not senha:
    raise EnvironmentError("❌ Credencial ausente: 'senha' não definida no .env")


# ==========================
# Abre navegador
# ==========================
driver = webdriver.Edge()
driver.get("https://volvoacademy.com.br/auth/signin")

# ==========================
# Login
# ==========================
campo = WebDriverWait(driver, 10).until(
    EC.presence_of_element_located((By.NAME, "scfInputUsername"))
)
campo.send_keys(usuarioadm)

campo = WebDriverWait(driver, 10).until(
    EC.presence_of_element_located((By.NAME, "scfInputPassword"))
)
campo.send_keys(senha)
campo.send_keys(Keys.ENTER)

time.sleep(4)  # Aguarda a página carregar completamente

# ==========================
# Abre página de criação
# ==========================
driver.get("https://volvoacademy.com.br/users/create")

time.sleep(4)  # Aguarda a página carregar completamente

# ==========================
# Preenche Nome
# ==========================
preencher_campo_visivel(
    driver,
    By.CSS_SELECTOR,
    '[data-cy="user-name"]',
    nome
)

# ==========================
# Preenche Email
# ==========================
preencher_campo_visivel(
    driver,
    By.ID,
    "email",
    email
)

# ==========================
# Preenche Usuario
# ==========================
preencher_campo_visivel(
    driver,
    By.CSS_SELECTOR,
    '[data-cy="username"]',
    usuario
)

# ==========================
# Preenche Cargo (Tipo do Usuário) e Nível
# ==========================

selecionar_opcao_visivel(
    driver,
    By.CSS_SELECTOR,
    "span.select2-selection--single",
    cargo
)

selecionar_nivel(driver, nivel)

# ==========================
# Preenche Senha do Usuario
# ==========================

preencher_campo_visivel(
    driver,
    By.CSS_SELECTOR,
    '[data-cy="password-user"]',
    senha_usuario
)

# ==========================
# Confirma Senha do Usuario
# ==========================

preencher_campo_visivel(
    driver,
    By.CSS_SELECTOR,
    '[data-cy="password-confirm"]',
    senha_usuario
)

# ==========================
# Checkbox "Enviar senha por e-mail"
# ==========================


checkbox = WebDriverWait(driver, 20).until(
    EC.presence_of_element_located((By.ID, "send-email"))
)

if not checkbox.is_selected():
    driver.execute_script("arguments[0].click();", checkbox)

# ==========================
# Habilitar cadastro completo
# ==========================

botao = WebDriverWait(driver, 20).until(
    EC.element_to_be_clickable(
        (By.CSS_SELECTOR, '[data-cy="btn-full-registration"]')
    )
)

driver.execute_script("arguments[0].click();", botao)

# ==========================
# Preencher ID Volvo/CPF
# ==========================

preencher_campo_visivel(
    driver,
    By.ID,
    "cpf",
    idvolvocpf
)

# ==========================
# Preencher Gestor Nome
# ==========================

preencher_campo_visivel(
    driver,
    By.CSS_SELECTOR,
    '[data-cy="empresa-input"]',
    gestor
)

# ==========================
# Preencher Gestor Email
# ==========================

preencher_campo_visivel(
    driver,
    By.CSS_SELECTOR,
    '[data-cy="filial-input"]',
    emailgestor
)

# ==========================
# Preencher Telefone
# ==========================

preencher_campo_visivel(
    driver,
    By.CSS_SELECTOR,
    '[data-cy="celular"]',
    telefonelimpo
)

# ==========================
# Preencher Setor
# ==========================

if setor != "":
    preencher_campo_visivel(
        driver,
        By.CSS_SELECTOR,
        '[data-cy="setor-input"]',
        setor
    )

# ==========================
# Preencher Data de Admissão
# ==========================

if dataadmissao != "":
    preencher_campo_visivel(
        driver,
        By.NAME,
        "custom_fields[data_de_admisso_5155]",
        dataadmissao
    )

# =========================
# Preencher Data de Mudança de Cargo
# ==========================

if datamudancacargo != "":
    preencher_campo_visivel(
        driver,
        By.NAME,
        "custom_fields[data_de_alterao_pa_6183]",
        datamudancacargo
    )

# ==========================
# Clica em Salvar
# ==========================

# ==========================
# Clica em Salvar (com retry automático para usuário duplicado)
# ==========================
print("\n Todos os campos preenchidos. Preparando para salvar o usuário...")
print("Atenção: Recomenda-se que o usuário seja salvo manualmente.")
flag = input("Deseja salvar o usuário? (s/n): ")
if flag.lower() != "s":
    print("Operação cancelada pelo usuário.")
    driver.quit()
    exit()

tentativas = 0
max_tentativas = 5
url_formulario = driver.current_url

while tentativas < max_tentativas:
    tentativas += 1
    print(f"\n🔄 Tentativa {tentativas} de {max_tentativas}...")

    # Fecha calendários/overlays abertos
    driver.execute_script("document.body.click();")

    salvar = WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, '[data-cy="btn-finalize"]'))
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", salvar)
    time.sleep(0.5)

    if not salvar.is_enabled():
        print("⚠️ Botão Salvar está desabilitado — algum campo obrigatório pode estar inválido.")
        driver.save_screenshot("botao_desabilitado.png")
        break

    try:
        salvar.click()
    except Exception as e:
        print(f"Clique normal falhou ({type(e).__name__}), usando JavaScript...")
        driver.execute_script("arguments[0].click();", salvar)

    # Espera: ou a URL muda (sucesso) ou aparece um alerta de erro
    try:
        WebDriverWait(driver, 15).until(
            lambda d: d.current_url != url_formulario
            or d.find_elements(By.CSS_SELECTOR, ".alert.alert-danger")
        )
    except TimeoutException:
        print("⚠️ Nada aconteceu após o clique. Verifique a tela.")
        driver.save_screenshot("sem_resposta.png")
        break

    if driver.current_url != url_formulario:
        print("\n✅ Usuário criado com sucesso!")
        break

    if verificar_erro_usuario_duplicado(driver):
        print("❌ Erro: Usuário já está sendo utilizado.")
        novo_usuario = input("Digite um novo nome de usuário: ").strip()
        if not novo_usuario:
            print("❌ Nome de usuário vazio. Cancelando.")
            driver.quit()
            exit()

     # Preenche o novo nome de usuário
        preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="username"]', novo_usuario)
        usuario = novo_usuario
        print(f"✅ Username atualizado para: {usuario}")
            
     #Preenche a senha novamente, caso o campo tenha sido limpo
        preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="password-user"]', senha_usuario)
     #Preenche a confirmação da senha novamente, caso o campo tenha sido limpo
        preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="password-confirm"]', senha_usuario)  
     #Preenche o cargo (tipo de usuário) novamente, caso o campo tenha sido limpo   
        selecionar_opcao_visivel(driver,By.CSS_SELECTOR,"span.select2-selection--single",cargo)
     #Preenche o nível novamente, caso o campo tenha sido limpo
        selecionar_nivel(driver, nivel)
        continue

    verificar_erro_validacao(driver)
    print("❌ Erros de validação encontrados. Revise e tente novamente.")
    driver.save_screenshot("erro_outras_validacoes.png")
    break
else:
    print(f"\n❌ Máximo de {max_tentativas} tentativas atingido.")
    driver.save_screenshot("max_tentativas.png")