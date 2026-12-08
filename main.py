from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
import os
import unicodedata
import re
import csv
import secrets
import string
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime

# =====================================================
# CONFIGURAÇÕES
# =====================================================

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

USUARIO_ADM = os.getenv("usuarioadm")
SENHA_ADM = os.getenv("senha")

# Caixa funcional (e-mail ou nome como aparece no Outlook).
# Vazio = usa a sua própria Caixa de Entrada.
CAIXA_FUNCIONAL = (os.getenv("caixa_funcional") or "dc@volvo.com").strip()
# Assunto enviado pelo Power Automate: "Criação de Usuário - (Nome)"
ASSUNTO_EMAIL = (os.getenv("assunto_email") or "Criação de Usuário").strip()

PASTA_PROCESSADOS = "10. Usuários Processados"  # pasta da caixa funcional
CATEGORIA_PROCESSADO = "Usuário criado"    # usada se não for possível mover o e-mail

# E-mails desses domínios são sempre "BRA - Colaborador Volvo Brasil"
DOMINIOS_VOLVO = ("@volvo.com", "@consultant.volvo.com")

# Registro dos usuários criados (pode apontar para uma pasta compartilhada no .env)
# Aceita %USERPROFILE% e ~, para o mesmo .env funcionar no computador de todos
# (pasta do SharePoint sincronizada pelo OneDrive).
# Caminho padrão: pasta do projeto no SharePoint (igual para toda a equipe).
# Pode ser trocado no .env com arquivo_registro=...
REGISTRO_PADRAO = (
    r"%USERPROFILE%\Volvo Group\Volvo Academy Brazil - Reference\01. Materiais Gerais da Área"
    r"\03. Plataforma - Guias e Tutoriais\03. Criação de Usuários\2. Automação de Criação de usuários"
    r"\registro_usuarios.csv"
)
_caminho_registro = os.getenv("arquivo_registro") or REGISTRO_PADRAO
ARQUIVO_REGISTRO = Path(os.path.expanduser(os.path.expandvars(_caminho_registro)))
COLUNAS_REGISTRO = [
    "data_criacao", "nome", "usuario", "email", "id_volvo_cpf", "telefone",
    "gestor", "email_gestor", "setor", "data_admissao", "cargo", "nivel",
]

# Caracteres especiais aceitos pela plataforma: ! @ # % & * ?
# ($ e outros símbolos são recusados como "ambíguos")
ESPECIAIS = "!@#%&*?"
# Letras e números sem os que se confundem ao digitar (l, I, O, 0, 1)
MAIUSCULAS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
MINUSCULAS = "abcdefghijkmnopqrstuvwxyz"
NUMEROS = "23456789"

URL_LOGIN = "https://volvoacademy.com.br/auth/signin"
URL_CRIAR = "https://volvoacademy.com.br/users/create"

PASTA_PRINTS = Path(__file__).parent / "prints"

def ligado(variavel, padrao=True):
    """Lê um switch sim/nao do .env."""
    valor = (os.getenv(variavel) or "").strip().lower()
    if not valor:
        return padrao
    return valor not in ("nao", "não", "n", "false", "0", "off")


# Switches do .env (todos "sim" por padrão)
NAVEGADOR_VISIVEL = ligado("navegador_visivel")   # nao = Edge oculto, sem janela
CONFIRMAR_USUARIO = ligado("confirmar_usuario")   # nao = usa o usuário sugerido
CONFIRMAR_EMAIL = ligado("confirmar_email")       # nao = cadastra sem perguntar c/p/e
CONFIRMAR_SALVAR = ligado("confirmar_salvar")     # nao = salva sem perguntar


# =====================================================
# FUNÇÕES DE TEXTO
# =====================================================

def normalizar(texto):
    """Remove acentos, espaços extras e padroniza para minúsculas."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = texto.encode("ASCII", "ignore").decode("ASCII")
    texto = texto.lower().strip()
    return " ".join(texto.split())


def formatar_data(data):
    """Converte a data do Forms (AAAA-MM-DD) para DD/MM/AAAA."""
    try:
        return datetime.strptime((data or "").strip()[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return ""


def limpar_telefone(telefone):
    numeros = re.sub(r"\D", "", telefone or "")

    if numeros.startswith("0"):
        numeros = numeros[1:]

    if len(numeros) == 11 and numeros[2] == "9":
        numeros = numeros[:2] + numeros[3:]

    return numeros


def extrair_email(texto):
    """Pega o primeiro e-mail do texto (ignora '<mailto:...>' do Outlook)."""
    achado = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", texto or "")
    return achado.group(0).lower() if achado else ""


# =====================================================
# LEITURA DOS DADOS (texto colado ou corpo do e-mail)
# =====================================================

CAMPOS = {
    "nome": ["nome", "nome completo", "full name", "nombre", "nombre completo"],
    "email": ["email", "e-mail", "correo electronico", "correo"],
    "telefone": ["telefone", "celular", "phone", "numero", "telefone celular"],
    "idvolvocpf": ["id volvo/cpf", "cpf/id volvo", "id volvo", "volvo id", "cpf"],
    "gestor": ["gestor", "nome do gestor", "gestor imediato", "manager",
               "jefe inmediato", "jefe", "supervisor", "supervisor imediato"],
    "emailgestor": ["email do gestor", "e-mail do gestor", "email gestor",
                    "e-mail gestor", "email manager", "manager email"],
    "dataadmissao": ["data admissao", "data de admissao", "admissao", "data admission"],
    "setor": ["setor", "departamento", "area"],
    "cargoanterior": ["cargo anterior", "cargo anterior (se houver)", "cargo antigo",
                      "antigo", "cargoantigo"],
    "datamudancacargo": ["data de mudanca de cargo", "data da mudanca de cargo",
                         "data da mudanca de cargo (se houver)", "mudanca de cargo"],
}

# rótulo normalizado -> campo
ROTULOS = {normalizar(r): campo for campo, lista in CAMPOS.items() for r in lista}


def identificar_rotulo(linha):
    """Se a linha for 'Rótulo: valor' com rótulo conhecido, devolve (campo, valor)."""
    if ":" not in linha:
        return None, ""
    chave, valor = linha.split(":", 1)
    chave = normalizar(chave).strip("*").strip()
    return ROTULOS.get(chave), valor.strip()


def extrair_dados(texto):
    """
    Lê 'Campo: valor'. Também aceita o valor na linha de baixo
    (formato comum nos e-mails do Power Automate).
    """
    dados = {campo: "" for campo in CAMPOS}
    linhas = [l.strip() for l in (texto or "").replace("\r", "").split("\n")]
    linhas = [l for l in linhas if l]

    i = 0
    while i < len(linhas):
        campo, valor = identificar_rotulo(linhas[i])
        if campo:
            if not valor and i + 1 < len(linhas) and identificar_rotulo(linhas[i + 1])[0] is None:
                valor = linhas[i + 1]
                i += 1
            if not dados[campo]:
                dados[campo] = valor
        i += 1

    return dados


def preparar(dados):
    """Aplica as regras de formatação da plataforma."""
    return {
        "nome": normalizar(dados["nome"]),
        "email": extrair_email(dados["email"]),
        "telefone": limpar_telefone(dados["telefone"]),
        "idvolvocpf": normalizar(dados["idvolvocpf"]),
        "gestor": normalizar(dados["gestor"]),
        "emailgestor": extrair_email(dados["emailgestor"]),
        "dataadmissao": formatar_data(dados["dataadmissao"]),
        "setor": normalizar(dados["setor"]),
        "cargoanterior": dados["cargoanterior"],
        "datamudancacargo": formatar_data(dados["datamudancacargo"]),
    }


def mostrar_resumo(d):
    print("\n===== DADOS LIDOS =====")
    print(f"Nome: {d['nome']}")
    print(f"Email: {d['email']}")
    print(f"Telefone: {d['telefone']}")
    print(f"CPF/ID Volvo: {d['idvolvocpf']}")
    print(f"Gestor: {d['gestor']}")
    print(f"E-mail Gestor: {d['emailgestor']}")
    print(f"Data Admissão: {d['dataadmissao']}")
    print(f"Setor: {d['setor']}")
    print(f"Cargo Anterior: {d['cargoanterior']}")
    print(f"Data Mudança de Cargo: {d['datamudancacargo']}")
    print("=======================\n")


def ler_colado():
    print("=" * 60)
    print("Cole os dados do usuário abaixo.")
    print("Quando terminar, pressione ENTER duas vezes.")
    print("=" * 60)

    linhas = []
    vazias = 0
    while True:
        linha = input()
        if linha.strip() == "":
            vazias += 1
            if vazias == 2:
                break
            continue
        vazias = 0
        linhas.append(linha)
    return "\n".join(linhas)


def escolher(pergunta, opcoes):
    """Repete a pergunta até receber uma opção válida."""
    while True:
        resposta = input(pergunta).strip().lower()
        if resposta in opcoes:
            return resposta
        print("❌ Opção inválida. Tente novamente.")


# =====================================================
# SENHA TEMPORÁRIA
# =====================================================

def gerar_senha(tamanho=10):
    """10 caracteres com pelo menos 1 maiúscula, 1 minúscula, 1 número e 1 especial."""
    obrigatorios = [
        secrets.choice(MAIUSCULAS),
        secrets.choice(MINUSCULAS),
        secrets.choice(NUMEROS),
        secrets.choice(ESPECIAIS),
    ]
    todos = MAIUSCULAS + MINUSCULAS + NUMEROS + ESPECIAIS
    resto = [secrets.choice(todos) for _ in range(tamanho - len(obrigatorios))]
    senha = obrigatorios + resto
    secrets.SystemRandom().shuffle(senha)
    return "".join(senha)


# =====================================================
# REGISTRO (CSV) E VERIFICAÇÃO DE DUPLICADOS
# =====================================================

def ler_registro():
    if not ARQUIVO_REGISTRO.exists():
        return []
    try:
        with open(ARQUIVO_REGISTRO, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f, delimiter=";"))
    except Exception as e:
        print(f"⚠️ Não foi possível ler o registro ({e}). A verificação de duplicados foi ignorada.")
        return []


def buscar_duplicados(d=None, usuario=None):
    """Procura no registro por mesmo e-mail, ID Volvo/CPF ou nome de usuário."""
    achados = []
    for r in ler_registro():
        motivos = []
        if d and d["email"] and (r.get("email") or "").lower() == d["email"]:
            motivos.append("e-mail")
        if d and d["idvolvocpf"] and normalizar(r.get("id_volvo_cpf")) == d["idvolvocpf"]:
            motivos.append("ID Volvo/CPF")
        if usuario and (r.get("usuario") or "").lower() == usuario.lower():
            motivos.append("usuário")
        if motivos:
            achados.append((r, motivos))
    return achados


def mostrar_duplicados(achados):
    print("\n⚠️ Já existe registro parecido em registro_usuarios.csv:")
    for r, motivos in achados:
        print(f"  • {r.get('nome')} ({r.get('usuario')}) · criado em {r.get('data_criacao')}"
              f" · mesmo {', '.join(motivos)}")


def preparar_registro():
    """
    Garante que o CSV de registro existe (cria só com o cabeçalho).
    Se a pasta não existir, provavelmente o SharePoint não está sincronizado.
    """
    if ARQUIVO_REGISTRO.exists():
        print(f"📒 Registro: {ARQUIVO_REGISTRO}")
        return

    if not ARQUIVO_REGISTRO.parent.exists():
        print(f"\n⚠️ A pasta do registro não foi encontrada:\n   {ARQUIVO_REGISTRO.parent}")
        print("   Confira se a pasta do SharePoint está sincronizada e se o caminho no .env está certo.")
        if escolher("Continuar sem registro compartilhado? (s/n): ", ("s", "n")) != "s":
            raise SystemExit("Execução cancelada.")
        return

    try:
        with open(ARQUIVO_REGISTRO, "w", newline="", encoding="utf-8-sig") as f:
            csv.DictWriter(f, fieldnames=COLUNAS_REGISTRO, delimiter=";").writeheader()
        print(f"📒 Registro criado: {ARQUIVO_REGISTRO}")
    except Exception as e:
        print(f"⚠️ Não foi possível criar o registro ({e}).")


def registrar_usuario(d, usuario, cargo, nivel):
    linha = {
        "data_criacao": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "nome": d["nome"], "usuario": usuario, "email": d["email"],
        "id_volvo_cpf": d["idvolvocpf"], "telefone": d["telefone"],
        "gestor": d["gestor"], "email_gestor": d["emailgestor"], "setor": d["setor"],
        "data_admissao": d["dataadmissao"], "cargo": cargo, "nivel": nivel,
    }
    novo = not ARQUIVO_REGISTRO.exists()
    try:
        with open(ARQUIVO_REGISTRO, "a", newline="", encoding="utf-8-sig") as f:
            escritor = csv.DictWriter(f, fieldnames=COLUNAS_REGISTRO, delimiter=";")
            if novo:
                escritor.writeheader()
            escritor.writerow(linha)
        print(f"📝 Registrado em: {ARQUIVO_REGISTRO}")
    except PermissionError:
        print("⚠️ Não foi possível gravar no registro: o arquivo está aberto no Excel?")
        print(f"   Anote manualmente: {linha}")


# =====================================================
# TIPO DE USUÁRIO -> CARGO (Select2) e NÍVEL (árvore)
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


def escolher_tipo():
    print("Escolha o tipo de usuário:")
    print("1 - Colaborador Volvo Brasil")
    print("2 - Colaborador Volvo Private Importers")
    print("3 - Colaborador Volvo Market Company")
    tipo = escolher("Tipo de usuário: ", ("1", "2", "3"))

    if tipo == "1":
        cargo, nivel = "BRA - Colaborador Volvo Brasil", "Volvo Fábrica"

    elif tipo == "2":
        print("\nQual o PI?")
        for codigo, pais in PRIVATE_IMPORTERS.items():
            rotulo = "PIS genérico (sem país)" if codigo == "0" else pais
            print(f"{codigo} - {rotulo}")
        pi = escolher("Qual o PI?: ", PRIVATE_IMPORTERS)
        cargo, nivel = "PIS - Colaborador Volvo Private Importers", PRIVATE_IMPORTERS[pi]

    else:
        print("\nQual o MC?")
        for codigo, (_, pais) in MARKET_COMPANIES.items():
            print(f"{codigo} - {pais}")
        mc = escolher("Qual o MC?: ", MARKET_COMPANIES)
        cargo, nivel = MARKET_COMPANIES[mc]

    print(f"\nCargo: {cargo}")
    print(f"Nível: {nivel}\n")
    return cargo, nivel


def definir_tipo(email):
    """E-mail Volvo = Colaborador Volvo Brasil. Demais: pergunta."""
    if email.endswith(DOMINIOS_VOLVO):
        cargo, nivel = "BRA - Colaborador Volvo Brasil", "Volvo Fábrica"
        print(f"Tipo definido pelo e-mail → Cargo: {cargo} · Nível: {nivel}\n")
        return cargo, nivel
    return escolher_tipo()


def escolher_usuario(nome):
    sugerido = normalizar(".".join(nome.split()))
    print(f"\nUsuário sugerido: {sugerido}")
    if CONFIRMAR_USUARIO:
        resposta = input("Deseja utilizar este usuário? (s/n): ").strip().lower()
        usuario = sugerido if resposta in ("", "s", "sim") else ""
    else:
        usuario = sugerido

    while True:
        if not usuario:
            usuario = input("Digite o nome de usuário desejado: ").strip()
            continue
        achados = buscar_duplicados(usuario=usuario)
        if not achados:
            break
        mostrar_duplicados(achados)
        print("Esse nome de usuário já foi usado. Escolha outro.")
        usuario = ""

    print(f"Usuário escolhido: {usuario}\n")
    return usuario


# =====================================================
# OUTLOOK (caixa funcional)
# =====================================================

def abrir_caixa_entrada(endereco):
    import win32com.client  # pywin32 (só necessário no modo e-mail)

    ns = win32com.client.Dispatch("Outlook.Application").GetNamespace("MAPI")

    if not endereco:
        return ns.GetDefaultFolder(6)  # 6 = Caixa de Entrada

    # 1) Caixa já adicionada ao Outlook (aparece na lista de pastas)
    for store in ns.Stores:
        if normalizar(store.DisplayName) == normalizar(endereco):
            return store.GetDefaultFolder(6)

    # 2) Abre como caixa compartilhada
    destinatario = ns.CreateRecipient(endereco)
    destinatario.Resolve()
    if not destinatario.Resolved:
        raise Exception(f"Não foi possível encontrar a caixa '{endereco}' no Outlook.")
    return ns.GetSharedDefaultFolder(destinatario, 6)


def buscar_emails(caixa):
    assunto = ASSUNTO_EMAIL.replace("'", "''")
    filtro = f"@SQL=\"urn:schemas:httpmail:subject\" LIKE '{assunto}%'"
    itens = caixa.Items.Restrict(filtro)
    itens.Sort("[ReceivedTime]")

    emails = []
    for item in itens:
        if getattr(item, "Class", None) != 43:  # 43 = e-mail
            continue
        if CATEGORIA_PROCESSADO in (item.Categories or ""):
            continue
        # Só assuntos que começam com o texto (ignora RE:, ENC:, FW: etc.)
        if not normalizar(item.Subject).startswith(normalizar(ASSUNTO_EMAIL)):
            continue
        emails.append(item)
    return emails


def tem_dados(corpo):
    """True se o texto já tem pelo menos um rótulo conhecido (Nome:, Email:...)."""
    return any(identificar_rotulo(l.strip())[0] for l in (corpo or "").splitlines())


def ler_corpo(item):
    """Lê o corpo do e-mail e avisa se os dados não estiverem acessíveis."""
    try:
        corpo = item.Body or ""
    except Exception:
        corpo = ""
    if not tem_dados(corpo):
        print("⚠️ Não foi possível ler os dados deste e-mail (ele pode estar protegido).")
    return corpo


def encontrar_pasta_processados(caixa):
    """Procura a pasta dentro da Caixa de Entrada e na raiz da caixa funcional."""
    alvo = normalizar(PASTA_PROCESSADOS)
    for local in (caixa, caixa.Parent):
        try:
            for pasta in local.Folders:
                if normalizar(pasta.Name) == alvo:
                    return pasta
        except Exception:
            continue
    return None


def marcar_processado(item, caixa):
    destino = encontrar_pasta_processados(caixa)
    if destino is not None:
        try:
            item.UnRead = False
            item.Move(destino)
            print(f"📁 E-mail movido para '{PASTA_PROCESSADOS}'.")
            return
        except Exception as e:
            print(f"⚠️ Não foi possível mover o e-mail ({e}).")
    else:
        print(f"⚠️ Pasta '{PASTA_PROCESSADOS}' não encontrada na caixa funcional.")

    try:
        categorias = item.Categories or ""
        item.Categories = f"{categorias}, {CATEGORIA_PROCESSADO}" if categorias else CATEGORIA_PROCESSADO
        item.UnRead = False
        item.Save()
        print(f"🏷️ E-mail marcado com a categoria '{CATEGORIA_PROCESSADO}'.")
    except Exception as e:
        print(f"⚠️ Não foi possível marcar o e-mail como processado ({e}). Mova-o manualmente.")


# =====================================================
# NAVEGADOR
# =====================================================

def abrir_navegador():
    opcoes = Options()
    if not NAVEGADOR_VISIVEL:
        opcoes.add_argument("--headless=new")
        opcoes.add_argument("--window-size=1920,2400")  # tela alta para a print pegar o formulário
        print("🕶️ Navegador oculto (navegador_visivel=nao).")
    return webdriver.Edge(options=opcoes)


def ler_valor_tela(driver, by, locator):
    for campo in driver.find_elements(by, locator):
        if campo.is_displayed():
            return campo.get_attribute("value") or ""
    return ""


def ler_texto_tela(driver, seletor):
    for el in driver.find_elements(By.CSS_SELECTOR, seletor):
        if el.is_displayed() and el.text.strip():
            return el.text.strip()
    return ""


def conferir_formulario(driver):
    """Com o navegador oculto: mostra no terminal o que está preenchido na página."""
    campos = [
        ("Nome", By.CSS_SELECTOR, '[data-cy="user-name"]'),
        ("E-mail", By.ID, "email"),
        ("Usuário", By.CSS_SELECTOR, '[data-cy="username"]'),
        ("ID Volvo/CPF", By.ID, "cpf"),
        ("Gestor", By.CSS_SELECTOR, '[data-cy="empresa-input"]'),
        ("E-mail gestor", By.CSS_SELECTOR, '[data-cy="filial-input"]'),
        ("Telefone", By.CSS_SELECTOR, '[data-cy="celular"]'),
        ("Setor", By.CSS_SELECTOR, '[data-cy="setor-input"]'),
        ("Data admissão", By.NAME, "custom_fields[data_de_admisso_5155]"),
        ("Mudança de cargo", By.NAME, "custom_fields[data_de_alterao_pa_6183]"),
    ]
    print("\n===== FORMULÁRIO PREENCHIDO =====")
    for rotulo, by, locator in campos:
        print(f"{rotulo}: {ler_valor_tela(driver, by, locator)}")
    print(f"Cargo: {ler_texto_tela(driver, '.select2-selection__rendered')}")
    print(f"Nível: {ler_texto_tela(driver, '.vue-treeselect__single-value')}")
    print("=================================")


def salvar_print(driver, nome):
    PASTA_PRINTS.mkdir(exist_ok=True)
    caminho = PASTA_PRINTS / f"{datetime.now():%Y%m%d_%H%M%S}_{nome}.png"
    driver.save_screenshot(str(caminho))
    print(f"📸 Print salva em: {caminho}")


def preencher_campo_visivel(driver, by, locator, texto, espera=10):
    """Espera o campo ficar visível e preenche via JS (evita o calendário sobreposto)."""
    def campo_visivel(d):
        for c in d.find_elements(by, locator):
            if c.is_displayed() and c.is_enabled():
                return c
        return False

    try:
        campo = WebDriverWait(driver, espera).until(campo_visivel)
    except TimeoutException:
        raise Exception(f"Nenhum campo visível encontrado: {locator}")

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    driver.execute_script("document.body.click();")
    driver.execute_script("""
        const campo = arguments[0];
        const valor = arguments[1];
        const setter = Object.getOwnPropertyDescriptor(
            window.HTMLInputElement.prototype, 'value'
        ).set;
        setter.call(campo, valor);
        campo.dispatchEvent(new Event('input', { bubbles: true }));
        campo.dispatchEvent(new Event('change', { bubbles: true }));
    """, campo, texto)
    driver.execute_script("document.body.click();")


def selecionar_opcao_visivel(driver, by, locator, texto_opcao):
    select = WebDriverWait(driver, 20).until(EC.element_to_be_clickable((by, locator)))
    select.click()

    busca = WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "input.select2-search__field"))
    )
    busca.clear()
    busca.send_keys(texto_opcao)

    opcao = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((
            By.XPATH,
            f"//li[contains(@class,'select2-results__option') and normalize-space()='{texto_opcao}']"
        ))
    )
    opcao.click()


def selecionar_nivel(driver, texto_nivel):
    """Seleciona o nível/país no vue-treeselect (liberado após escolher o cargo)."""
    alvo = normalizar(texto_nivel)

    def campo_liberado(d):
        for campo in d.find_elements(By.CSS_SELECTOR, ".vue-treeselect"):
            classes = campo.get_attribute("class") or ""
            if campo.is_displayed() and "vue-treeselect--disabled" not in classes:
                return campo
        return False

    container = WebDriverWait(driver, 20).until(campo_liberado)
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", container)

    container.find_element(By.CSS_SELECTOR, ".vue-treeselect__control").click()
    entrada = container.find_element(By.CSS_SELECTOR, "input.vue-treeselect__input")
    entrada.send_keys(texto_nivel)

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
        for erro in alerta.find_elements(By.TAG_NAME, "li"):
            texto = erro.text.strip().lower()
            if "usuário já está sendo utilizado" in texto or "user already in use" in texto:
                return True
        return False
    except TimeoutException:
        return False


def fazer_login(driver):
    driver.get(URL_LOGIN)
    campo = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "scfInputUsername"))
    )
    campo.send_keys(USUARIO_ADM)
    campo = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "scfInputPassword"))
    )
    campo.send_keys(SENHA_ADM)
    campo.send_keys(Keys.ENTER)

    try:
        WebDriverWait(driver, 30).until(lambda d: "/auth/signin" not in d.current_url)
    except TimeoutException:
        salvar_print(driver, "erro_login")
        raise Exception("Login não concluído. Confira usuarioadm e senha no .env.")
    print("🔐 Login realizado.")


def preencher_formulario(driver, d, usuario, cargo, nivel, senha):
    driver.get(URL_CRIAR)
    WebDriverWait(driver, 30).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-cy="user-name"]'))
    )

    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="user-name"]', d["nome"])
    preencher_campo_visivel(driver, By.ID, "email", d["email"])
    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="username"]', usuario)

    # Cargo e nível
    selecionar_opcao_visivel(driver, By.CSS_SELECTOR, "span.select2-selection--single", cargo)
    selecionar_nivel(driver, nivel)

    # Senha
    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="password-user"]', senha)
    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="password-confirm"]', senha)

    # Enviar senha por e-mail
    checkbox = WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.ID, "send-email"))
    )
    if not checkbox.is_selected():
        driver.execute_script("arguments[0].click();", checkbox)

    # Cadastro completo
    botao = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-cy="btn-full-registration"]'))
    )
    driver.execute_script("arguments[0].click();", botao)

    preencher_campo_visivel(driver, By.ID, "cpf", d["idvolvocpf"])
    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="empresa-input"]', d["gestor"])
    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="filial-input"]', d["emailgestor"])
    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="celular"]', d["telefone"])

    if d["setor"]:
        preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="setor-input"]', d["setor"])
    if d["dataadmissao"]:
        preencher_campo_visivel(driver, By.NAME, "custom_fields[data_de_admisso_5155]", d["dataadmissao"])
    if d["datamudancacargo"]:
        preencher_campo_visivel(driver, By.NAME, "custom_fields[data_de_alterao_pa_6183]", d["datamudancacargo"])


def repreencher_apos_erro(driver, senha, cargo, nivel):
    """Depois de um erro, a plataforma limpa cargo, nível e senha: preenche de novo."""
    # Cargo (só seleciona de novo se não estiver mais selecionado)
    if normalizar(cargo) not in normalizar(ler_texto_tela(driver, ".select2-selection__rendered")):
        selecionar_opcao_visivel(driver, By.CSS_SELECTOR, "span.select2-selection--single", cargo)
    # Nível
    if normalizar(ler_texto_tela(driver, ".vue-treeselect__single-value")) != normalizar(nivel):
        selecionar_nivel(driver, nivel)

    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="password-user"]', senha)
    preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="password-confirm"]', senha)
    try:
        checkbox = driver.find_element(By.ID, "send-email")
        if not checkbox.is_selected():
            driver.execute_script("arguments[0].click();", checkbox)
    except Exception:
        pass


def salvar_formulario(driver, usuario, senha, cargo, nivel):
    """Clica em Salvar. Devolve o nome de usuário criado, ou None se não salvou."""
    max_tentativas = 5
    url_formulario = driver.current_url

    for tentativa in range(1, max_tentativas + 1):
        print(f"\n🔄 Tentativa {tentativa} de {max_tentativas}...")
        driver.execute_script("document.body.click();")

        salvar = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[data-cy="btn-finalize"]'))
        )
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", salvar)
        time.sleep(0.5)

        if not salvar.is_enabled():
            print("⚠️ Botão Salvar está desabilitado — algum campo obrigatório pode estar inválido.")
            salvar_print(driver, "botao_desabilitado")
            return None

        try:
            salvar.click()
        except Exception as e:
            print(f"Clique normal falhou ({type(e).__name__}), usando JavaScript...")
            driver.execute_script("arguments[0].click();", salvar)

        try:
            WebDriverWait(driver, 15).until(
                lambda d: d.current_url != url_formulario
                or d.find_elements(By.CSS_SELECTOR, ".alert.alert-danger")
            )
        except TimeoutException:
            print("⚠️ Nada aconteceu após o clique. Verifique a tela.")
            salvar_print(driver, "sem_resposta")
            return None

        if driver.current_url != url_formulario:
            print("\n✅ Usuário criado com sucesso!")
            return usuario

        if verificar_erro_usuario_duplicado(driver):
            print("❌ Erro: Usuário já está sendo utilizado.")
            novo = input("Digite um novo nome de usuário (vazio = cancelar): ").strip()
            if not novo:
                return None
            preencher_campo_visivel(driver, By.CSS_SELECTOR, '[data-cy="username"]', novo)
            repreencher_apos_erro(driver, senha, cargo, nivel)
            usuario = novo
            print(f"✅ Username atualizado para: {usuario}")
            continue

        verificar_erro_validacao(driver)
        print("❌ Erros de validação encontrados. Revise na tela.")
        salvar_print(driver, "erro_outras_validacoes")
        return None

    print(f"\n❌ Máximo de {max_tentativas} tentativas atingido.")
    salvar_print(driver, "max_tentativas")
    return None


def cadastrar(driver, d):
    """Fluxo completo de um usuário. Devolve True se foi criado."""
    if not d["nome"]:
        print("❌ Nome não encontrado nos dados. Usuário ignorado.")
        return False

    achados = buscar_duplicados(d)
    if achados:
        mostrar_duplicados(achados)
        if escolher("Continuar mesmo assim? (s/n): ", ("s", "n")) != "s":
            print("Usuário pulado.")
            return False

    usuario = escolher_usuario(d["nome"])
    cargo, nivel = definir_tipo(d["email"])
    senha = gerar_senha()

    try:
        preencher_formulario(driver, d, usuario, cargo, nivel, senha)
    except Exception as e:
        print(f"❌ Erro ao preencher o formulário: {e}")
        salvar_print(driver, "erro_preenchimento")
        return False

    if NAVEGADOR_VISIVEL:
        print("\nTodos os campos preenchidos. Revise o formulário na tela.")
    else:
        conferir_formulario(driver)
    if CONFIRMAR_SALVAR:
        if escolher("Deseja salvar o usuário? (s/n): ", ("s", "n")) != "s":
            print("Usuário não salvo.")
            return False
    else:
        print("Salvando automaticamente (confirmar_salvar=nao)...")

    usuario_criado = salvar_formulario(driver, usuario, senha, cargo, nivel)
    if not usuario_criado:
        return False

    registrar_usuario(d, usuario_criado, cargo, nivel)
    return True


# =====================================================
# EXECUÇÃO
# =====================================================

def main():
    if not USUARIO_ADM:
        raise EnvironmentError("❌ Credencial ausente: 'usuarioadm' não definida no .env")
    if not SENHA_ADM:
        raise EnvironmentError("❌ Credencial ausente: 'senha' não definida no .env")

    preparar_registro()
    PASTA_PRINTS.mkdir(exist_ok=True)

    print("\nComo deseja carregar os dados?")
    print(f"1 - Ler e-mails \"{ASSUNTO_EMAIL}\" da {CAIXA_FUNCIONAL or 'minha Caixa de Entrada'}")
    print("2 - Colar os dados manualmente")
    modo = escolher("Opção: ", ("1", "2"))

    emails, caixa = [], None
    if modo == "1":
        caixa = abrir_caixa_entrada(CAIXA_FUNCIONAL)
        emails = buscar_emails(caixa)
        if not emails:
            print("\n📭 Nenhum e-mail pendente encontrado.")
            return
        print(f"\n📬 {len(emails)} e-mail(s) pendente(s) encontrado(s).")

    driver = abrir_navegador()
    criados = 0
    try:
        fazer_login(driver)

        if modo == "1":
            for n, item in enumerate(emails, start=1):
                try:
                    recebido = item.ReceivedTime.strftime("%d/%m/%Y %H:%M")
                except Exception:
                    recebido = ""
                print("\n" + "=" * 60)
                print(f"E-mail {n} de {len(emails)} · {item.Subject} · {recebido}")
                print("=" * 60)

                dados = preparar(extrair_dados(ler_corpo(item)))
                mostrar_resumo(dados)

                if CONFIRMAR_EMAIL:
                    acao = escolher("Cadastrar (c), pular (p) ou encerrar (e)? ", ("c", "p", "e"))
                    if acao == "e":
                        break
                    if acao == "p":
                        continue

                if cadastrar(driver, dados):
                    criados += 1
                    marcar_processado(item, caixa)
        else:
            while True:
                dados = preparar(extrair_dados(ler_colado()))
                mostrar_resumo(dados)
                if cadastrar(driver, dados):
                    criados += 1
                if escolher("\nCadastrar outro usuário? (s/n): ", ("s", "n")) != "s":
                    break

        print(f"\n🏁 Fim. Usuários criados nesta execução: {criados}")
    finally:
        if NAVEGADOR_VISIVEL:
            input("\nPressione ENTER para fechar o navegador...")
        driver.quit()


if __name__ == "__main__":
    main()
