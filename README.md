# Criador de Usuários - Volvo Academy

## Descrição

Este projeto automatiza o processo de criação de usuários na plataforma **Volvo Academy** utilizando **Python** e **Selenium**.

Após realizar o login na plataforma, o script navega automaticamente até a tela de cadastro de usuários, preenche todos os campos obrigatórios e salva o novo usuário.

Os dados do usuário são inseridos em um único bloco de texto, sendo convertidos automaticamente em variáveis utilizadas pelo script.

---

## Funcionalidades

- Login automático na Volvo Academy
- Navegação automática até a página de criação de usuários
- Leitura de um bloco de texto contendo os dados do usuário
- Conversão automática do texto em um dicionário
- Preenchimento automático de todos os campos do formulário
- Seleção automática do tipo de usuário
- Marcação da opção **Enviar senha por e-mail**
- Exibição do cadastro completo
- Salvamento do usuário

---

## Tecnologias utilizadas

- Python 3
- Selenium
- python-dotenv
- Microsoft Edge WebDriver

---

## Instalação

Clone o repositório:

```bash
git clone <URL_DO_REPOSITORIO>
```

Entre na pasta do projeto:

```bash
cd CriarUsuariosVA
```

Instale as dependências:

```bash
pip install selenium python-dotenv
```

---

## Arquivo `.env`

Crie um arquivo chamado `.env` na raiz do projeto.

Exemplo:

```env
usuarioadm=seu.usuario
senha=sua_senha
```

Essas credenciais serão utilizadas para realizar o login automaticamente.

---

## Como utilizar

Execute o script:

```bash
python Usuarios_Plataforma_VA.py
```

O programa solicitará que seja colado um bloco de informações.

Exemplo:

```text
Nome: João Silva
Email: joao.silva@volvo.com
Telefone: (41) 99999-9999
ID VOLVO/CPF: A123456
Gestor: Carlos Souza
E-mail do Gestor: carlos.souza@volvo.com
Data admissão: 01/06/2026
Setor: Engenharia de Manutenção
```

Após colar todas as informações, pressione **ENTER** duas vezes.

O script irá:

1. Ler os dados
2. Converter as informações em variáveis
3. Realizar login na plataforma
4. Abrir a tela de criação de usuários
5. Preencher todos os campos automaticamente
6. Salvar o cadastro

---

## Estrutura esperada dos dados

O texto informado deve seguir o seguinte formato:

```text
Nome:
Email:
Telefone:
ID VOLVO/CPF:
Gestor:
E-mail do Gestor:
Data admissão:
Setor:
```

A ordem das informações pode ser alterada, desde que os nomes dos campos permaneçam os mesmos.

---

## Campos preenchidos automaticamente

- Nome
- E-mail
- Tipo de usuário
- Senha
- Confirmação da senha
- CPF / ID Volvo
- Gestor
- E-mail do gestor
- Telefone
- Setor
- Data de admissão
- Enviar senha por e-mail
- Cadastro completo
- Salvar usuário

---

## Estrutura do projeto

```text
CriarUsuariosVA/
│
├── Usuarios_Plataforma_VA.py
├── .env
├── README.md
└── requirements.txt
```

---

## Dependências

Instale as dependências com:

```bash
pip install selenium python-dotenv
```

Além disso, é necessário possuir:

- Microsoft Edge instalado
- Microsoft Edge WebDriver compatível com a versão do navegador

---

## Observações

- As credenciais de acesso não devem ser armazenadas diretamente no código. Utilize sempre o arquivo `.env`.
- O script depende da estrutura atual da página da Volvo Academy. Alterações na interface da plataforma podem exigir ajustes nos seletores utilizados pelo Selenium.
- Recomenda-se testar o script em um ambiente de homologação antes de utilizá-lo em produção.

---

## Autor

**Caio Muniz Costa**

Projeto desenvolvido para automatizar o cadastro de usuários na plataforma Volvo Academy utilizando Python e Selenium.