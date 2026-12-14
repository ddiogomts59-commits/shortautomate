# Gameplay de Milhões (`@gameplaydemilhoes`) — Automação Multi-Plataforma

Ferramenta de automação de edição e publicação de vídeos curtos de games (**YouTube Shorts, TikTok, Instagram Reels e Facebook Reels**) com validação de conformidade, transcrição local e legendas sincronizadas.

> **Documentação Técnica e Comandos CLI:** consulte [SETUP.md](SETUP.md).  
> **Documento dedicado da Política de Privacidade:** [PRIVACY_POLICY.md](PRIVACY_POLICY.md).

---

## Política de Privacidade / Privacy Policy

**Última atualização / Last updated:** 14/12/2026  
**Aplicativo / App:** Gameplay de Milhões (`@gameplaydemilhoes`)  
**Contato / Contact:** `[SEU_EMAIL@DOMINIO.COM]` *(substitua pelo seu e-mail real antes de enviar para revisão no Facebook, Google/YouTube e TikTok)*

### 1. Dados Acessados e Finalidade (PT-BR)
O aplicativo **Gameplay de Milhões** é uma ferramenta privada de automação operada pelo titular dos canais conectados para publicar vídeos curtos (Shorts/Reels) via APIs oficiais:
- **YouTube (Google OAuth / YouTube Data API v3):** utiliza o escopo `youtube.upload` e leitura básica do canal autenticado apenas para enviar vídeos Shorts, definir título/descrição/tags e agendar publicação (`publishAt`).
- **Meta (Facebook & Instagram Graph API):** utiliza tokens de Página do Facebook e conta Instagram Business/Creator apenas para enviar Reels, acompanhar status de processamento e publicar na conta do titular.
- **TikTok (Content Posting API):** utiliza token OAuth (`video.upload` / `video.publish`) apenas para enviar vídeos verticais e definir metadados de publicação.

**Compromisso de Privacidade e Uso Limitado:**  
Não coletamos dados de visitantes externos, não vendemos nem compartilhamos informações ou tokens com terceiros, e não utilizamos dados obtidos via APIs para treinar modelos externos. O uso de dados provenientes das APIs do Google segue integralmente a [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), incluindo os requisitos de **Uso Limitado (Limited Use)**, e está em conformidade com a **LGPD (Lei nº 13.709/2018)**.

### 2. Armazenamento e Exclusão de Dados (User Data Deletion)
Todos os tokens e registros de publicação são mantidos apenas localmente no ambiente do operador (`config/credentials.yaml`, `config/youtube_token.json`, `data/automation.db`), fora de repositórios públicos.

Para revogar o acesso e solicitar a exclusão completa dos dados a qualquer momento:
1. **Google / YouTube:** remova o app em [Google Account Permissions](https://myaccount.google.com/permissions).
2. **Facebook / Instagram:** remova o app em **Configurações → Integrações comerciais / Aplicativos e sites**.
3. **TikTok:** revogue a permissão em **Configurações → Segurança → Gerenciar permissões de aplicativos**.
4. **Solicitação direta:** envie um e-mail para **`[SEU_EMAIL@DOMINIO.COM]`** com o assunto `"Exclusão de Dados - Gameplay de Milhões"`. Todos os dados locais associados serão removidos em até **48 horas**.

---

### 3. English Summary (For Platform App Reviewers — Meta, Google, TikTok)
**Gameplay de Milhões** (`@gameplaydemilhoes`) is a creator automation tool used exclusively by the authenticated account owner to upload and schedule short-form gaming videos to their own **YouTube**, **Facebook**, **Instagram**, and **TikTok** channels via official APIs.
- **No Third-Party Sharing:** Tokens and channel identifiers are stored strictly locally and are never sold, rented, or shared with third parties.
- **Google API Compliance:** Adherence to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including **Limited Use** requirements.
- **Data Deletion:** Users may revoke OAuth permissions directly in Google, Meta, or TikTok settings, delete local token/database files, or request deletion by emailing **`[SEU_EMAIL@DOMINIO.COM]`** (processed within 48 hours).

---

## Termos de Uso / Terms of Service
O uso do aplicativo destina-se exclusivamente à publicação de conteúdo autorizado e transformativo pelo proprietário das contas conectadas, em conformidade com os Termos de Serviço do YouTube, Meta (Facebook/Instagram), TikTok e Twitch.
