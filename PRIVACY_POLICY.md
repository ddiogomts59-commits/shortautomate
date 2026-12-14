# Política de Privacidade / Privacy Policy — Gameplay de Milhões

**Última atualização / Last updated:** 14 de dezembro de 2026 / December 14, 2026  
**Aplicativo / Application:** Gameplay de Milhões (`@gameplaydemilhoes`)  
**Responsável / Controller:** `[SEU NOME OU RAZÃO SOCIAL]`  
**Contato / Contact Email:** `[SEU_EMAIL@DOMINIO.COM]`  

---

## 🇧🇷 Português (PT-BR) — Política de Privacidade

Esta Política de Privacidade descreve como o aplicativo **Gameplay de Milhões** coleta, utiliza, armazena e protege informações ao interagir com as APIs oficiais do **YouTube (Google API Services)**, **Facebook e Instagram (Meta Graph API)** e **TikTok (TikTok for Developers / Content Posting API)**, em conformidade com a **Lei Geral de Proteção de Dados (LGPD — Lei nº 13.709/2018)**.

### 1. Dados Coletados e Permissões Utilizadas
O aplicativo opera exclusivamente como ferramenta de automação de publicação de conteúdo próprio do proprietário da conta autenticada. Não coletamos dados pessoais de visitantes públicos nem comercializamos informações de terceiros.

Dependendo das integrações ativadas pelo titular da conta, o sistema acessa apenas os tokens e metadados estritamente necessários:
- **YouTube (Google OAuth 2.0 / YouTube Data API v3):** tokens de acesso OAuth (`youtube.upload`), ID e nome do canal autenticado para envio de vídeos Shorts e configuração de título, descrição, tags e agendamento (`publishAt`).
- **Meta (Facebook & Instagram Graph API):** token de acesso de Página/Conta Business, ID da Página do Facebook, ID da conta Instagram Business/Creator, permissões para publicação de Reels e verificação de status do container de mídia (`pages_show_list`, `pages_read_engagement`, `instagram_basic`, `instagram_content_publish`).
- **TikTok (Content Posting API):** token de acesso OAuth (`video.upload` / `video.publish`) para envio direto de vídeos verticais e definição de título, descrição e privacidade.

### 2. Finalidade e Uso das Informações
Os dados e tokens obtidos são utilizados **exclusivamente** para:
1. Autenticar as contas pertencentes ao operador do canal **@gameplaydemilhoes**;
2. Enviar e agendar vídeos curtos (Shorts/Reels) previamente validados pelo módulo de conformidade;
3. Registrar localmente o ID da publicação e o status de envio (sucesso, agendado ou erro) para evitar postagens duplicadas.

**Declaração de Uso Limitado (Google API Services User Data Policy):**  
O uso e a transferência pelo **Gameplay de Milhões** de informações recebidas das APIs do Google estão em estrita conformidade com a [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), incluindo os requisitos de **Uso Limitado (Limited Use)**. Não vendemos, alugamos, compartilhamos com terceiros nem utilizamos dados obtidos via API para treinar modelos de inteligência artificial externos ou exibir anúncios.

### 3. Armazenamento e Segurança
- Credenciais OAuth, tokens e banco de histórico (`SQLite`) ficam armazenados **localmente no ambiente privado do operador**, protegidos fora do controle de versão (`.gitignore`).
- Nenhum dado sensível ou token é exposto publicamente ou enviado a servidores terceiros não autorizados.

### 4. Retenção e Instruções para Exclusão de Dados (User Data Deletion)
Os tokens permanecem armazenados apenas enquanto o operador mantiver a conta conectada. Você pode revogar o acesso e excluir todos os seus dados a qualquer momento:
1. **Revogação direta nas plataformas:**
   - **Google / YouTube:** acesse [Permissões da Conta Google](https://myaccount.google.com/permissions) e remova o acesso do aplicativo.
   - **Facebook / Instagram:** acesse **Configurações e privacidade → Configurações → Integrações comerciais** (ou **Aplicativos e sites**) e remova o aplicativo.
   - **TikTok:** acesse **Configurações e privacidade → Segurança → Gerenciar permissões de aplicativos** e revogue o acesso.
2. **Exclusão local ou solicitação por e-mail:**
   - Apague os arquivos `config/credentials.yaml`, `config/youtube_token.json` e `data/automation.db` do ambiente local; ou
   - Envie um e-mail para **`[SEU_EMAIL@DOMINIO.COM]`** com o assunto `"Exclusão de Dados - Gameplay de Milhões"`, informando o ID da conta/página. Todas as credenciais e registros associados serão removidos em até **48 horas**.

---

## 🇺🇸 English — Privacy Policy & Data Deletion Instructions

This Privacy Policy explains how **Gameplay de Milhões** (`@gameplaydemilhoes`) accesses, uses, stores, and deletes data when integrating with **YouTube Data API v3 (Google)**, **Facebook & Instagram Graph API (Meta)**, and **TikTok Content Posting API**.

### 1. Data Accessed
The application is operated exclusively by the content owner to automate video publishing to their own authorized social media accounts. We do **not** collect personal data from external public users.
- **YouTube / Google:** OAuth 2.0 credentials (`youtube.upload`) and basic channel identifier (`title`, `id`) to upload Shorts and set metadata/schedule (`publishAt`).
- **Meta (Facebook & Instagram):** Page/Creator IDs and access tokens solely to upload Reels and check media container processing status.
- **TikTok:** OAuth access token (`video.upload` / `video.publish`) solely to upload and publish vertical videos.

### 2. How Data Is Used & Limited Use Compliance
All accessed tokens and metadata are used **solely** to publish user-approved short-form videos and track local publication status (to prevent duplicate uploads).
- We **never** sell, rent, transfer, or disclose API data to third parties, data brokers, or advertisers.
- **Google API Services User Data Policy:** Gameplay de Milhões' use and transfer to any other app of information received from Google APIs will adhere to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the **Limited Use** requirements.

### 3. Data Storage & Retention
OAuth tokens and publication logs are stored locally on the account owner's private environment and retained only until the owner revokes access or deletes the local configuration/database files.

### 4. User Data Deletion Instructions
To disconnect the application and delete all associated data:
1. Revoke access via your account settings on [Google Permissions](https://myaccount.google.com/permissions), Meta **Business Integrations / Apps and Websites**, or TikTok **Manage App Permissions**.
2. Delete local token/database files (`config/credentials.yaml`, `config/youtube_token.json`, `data/automation.db`), or send a deletion request to **`[SEU_EMAIL@DOMINIO.COM]`** with subject `"Data Deletion Request - Gameplay de Milhões"`. Requests are completed within **48 hours**.

---

## Termos de Uso / Terms of Service (Resumo)
O **Gameplay de Milhões** destina-se exclusivamente à automação de conteúdo transformativo e autorizado pelo titular das contas conectadas, respeitando os Termos de Serviço e Diretrizes da Comunidade do YouTube, Facebook, Instagram, TikTok e Twitch.
