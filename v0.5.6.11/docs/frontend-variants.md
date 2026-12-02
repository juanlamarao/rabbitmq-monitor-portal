# Seleção da interface do Portal

| `FRONTEND_VARIANT` | Interface |
| --- | --- |
| `classic` | Interface atual e padrão quando a variável é omitida. |
| `modern` | Temas claro e escuro baseados nos tokens semânticos, espaçamento, densidade e navegação do Design System v0.2, com identidade visual do BTG. |

As variantes compartilham sessão, permissões, navegação por rota, clientes de API e telas de operação. A variante moderna usa tema MUI, navegação e login próprios. A aparência Corporate/Workspace já salva no Portal continua determinando a tela inicial. A adaptação visual usa os tokens do Design System diretamente no frontend e o build usa as dependências que o Portal já instala.

A variante moderna acompanha o tema do sistema por padrão. Para fixar o tema claro ou escuro, use o menu do usuário. A preferência fica no navegador.

## Desenvolvimento com Vite

Dentro de `frontend/`, com as dependências instaladas, inicie o servidor com a variante escolhida.

```powershell
$env:FRONTEND_VARIANT = 'modern'
npm run dev
```

Use `classic` para iniciar com a interface original. Reinicie o Vite para aplicar a troca. No Vite direto, a API precisa estar disponível em `VITE_API_BASE_URL` ou em `/api` por meio de um proxy. O Compose local já configura o encaminhamento de `/api` pelo Nginx.

## Docker Compose local

Na raiz da versão, com o laboratório já configurado, reconstrua apenas o serviço de frontend.

```powershell
$env:FRONTEND_VARIANT = 'modern'
docker compose --env-file k8s/local/.env.local -f k8s/local/compose.yaml -p portal-v05611 up -d --build --no-deps rabbitmq-monitor-frontend
```

## Azure DevOps e EKS

No build de `Dockerfile_frontend`, passe `--build-arg FRONTEND_VARIANT=modern` para selecionar a nova interface. Publique uma tag de imagem por variante conforme a convenção corporativa e aponte `ImageName1` para a imagem desejada no estágio. Uma imagem Nginx já construída contém a variante selecionada no build. A troca no EKS é feita pela referência da imagem do frontend. [Deploy no Azure DevOps](../AZURE_DEVOPS_DEPLOY.md)
