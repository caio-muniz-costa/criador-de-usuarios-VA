# Criador de Usuários - Volvo Academy

Automatiza o cadastro de usuários na plataforma **Volvo Academy** com **Python** e **Selenium**.

O script lê os pedidos enviados pelo Microsoft Forms (via Power Automate) na caixa funcional **dc@volvo.com**, preenche o formulário da plataforma, salva o usuário e registra o cadastro numa planilha compartilhada no SharePoint.

---

## Funcionalidades

- Leitura automática dos e-mails "Criação de Usuário - (Nome)" no Outlook
- Modo manual: colar os dados no terminal
- Login automático e preenchimento de todos os campos do formulário
- Cargo e nível definidos automaticamente para e-mails `@volvo.com` e `@consultant.volvo.com` (BRA - Colaborador Volvo Brasil · Volvo Fábrica)
- Menu de Private Importers e Market Companies para os demais casos
- Senha temporária aleatória para cada usuário, enviada pela própria plataforma
- Registro em CSV compartilhado e aviso de duplicados (e-mail, ID Volvo/CPF ou nome de usuário)
- E-mails processados movidos para a pasta **10. Usuários Processados**
- Navegador visível ou oculto e confirmações configuráveis no `.env`

---

## Requisitos

- Windows com **Outlook clássico** aberto e com acesso à caixa dc@volvo.com (o Novo Outlook não é compatível)
- Microsoft Edge
- Python 3
- Pasta do projeto no SharePoint sincronizada pelo OneDrive

---

## Instalação

```bash
git clone https://github.com/caio-muniz-costa/criador-de-usuarios-VA.git
cd criador-de-usuarios-VA
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install pywin32
```

O Selenium baixa automaticamente o driver compatível com o Edge.

---

## Arquivo `.env`

Crie um arquivo `.env` na pasta do projeto. Ele **não** deve ir para o repositório (já está no `.gitignore`).

```env
# Obrigatórias
usuarioadm=seu.usuario
senha=sua_senha
arquivo_registro=%USERPROFILE%\Volvo Group\Volvo Academy Brazil - Reference\01. Materiais Gerais da Área\03. Plataforma - Guias e Tutoriais\03. Criação de Usuários\2. Automação de Criação de usuários\registro_usuarios.csv

# Opcionais (valores padrão entre parênteses)
caixa_funcional=dc@volvo.com          # (dc@volvo.com)
assunto_email=Criação de Usuário      # (Criação de Usuário)
navegador_visivel=sim                 # nao = Edge roda oculto
confirmar_usuario=sim                 # nao = usa o usuário sugerido sem perguntar
confirmar_email=sim                   # nao = cadastra cada e-mail sem perguntar c/p/e
confirmar_salvar=sim                  # nao = salva sem perguntar
```

Para achar o caminho do `arquivo_registro`, clique com o botão direito na pasta sincronizada e escolha **Copiar como caminho**. Troque o início `C:\Users\<seu usuário>` por `%USERPROFILE%`.

---

## Como usar

Dê dois cliques em **`Criar Usuarios.bat`**, ou rode no terminal:

```bash
python main.py
```

1. Escolha **1** para ler os e-mails ou **2** para colar os dados.
2. Confira o resumo "DADOS LIDOS".
3. Confirme o nome de usuário sugerido (`nome.sobrenome`).
4. Para e-mails fora da Volvo, escolha o tipo e o país.
5. Revise o formulário (na tela ou no terminal, se o navegador estiver oculto) e salve.

Quando o usuário é criado, o e-mail vai para **10. Usuários Processados** e uma linha é gravada no `registro_usuarios.csv`. E-mails pulados ou não salvos continuam na Caixa de Entrada e aparecem de novo na próxima execução.

Só são lidos e-mails cujo assunto **começa** com o texto de `assunto_email`; respostas (RE:) e encaminhamentos (ENC:) são ignorados. Os e-mails não podem estar criptografados: no Power Automate, use a etiqueta **Confidential\No Encryption**.

---

## Formato dos dados

Um campo por linha. O valor pode estar na mesma linha do rótulo ou na linha de baixo:

```text
Nome: João Silva
Email: joao.silva@volvo.com
Telefone: (41) 99999-9999
ID Volvo: A123456
Gestor: Carlos Souza
E-mail do Gestor: carlos.souza@volvo.com
Data de admissão: 2026-06-01
Setor: Engenharia de Manutenção
Cargo anterior: Analista
Data de mudança de cargo: 2026-10-01
```

Datas no formato do Forms (`AAAA-MM-DD`); o script converte para `DD/MM/AAAA`.

---

## Estrutura do projeto

```text
criador-de-usuarios-VA/
├── main.py
├── Criar Usuarios.bat
├── requirements.txt
├── README.md
├── .env                 (não versionado)
└── prints/              (prints de erro, não versionado)
```

---

## Observações

- O CSV de registro deve ser consultado pelo navegador (SharePoint). Aberto no Excel do computador, ele impede a gravação.
- O registro só conhece usuários criados pelo script.
- Alterações na interface da Volvo Academy podem exigir ajustes nos seletores do Selenium.
- O guia completo de uso está em `guia_criador_usuarios_va.html`.

---

## Autor

**Caio Muniz Costa**
