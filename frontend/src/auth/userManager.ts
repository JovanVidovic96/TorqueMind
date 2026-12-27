import { InMemoryWebStorage, UserManager, WebStorageStateStore } from 'oidc-client-ts';

const authority =
  import.meta.env.VITE_OIDC_AUTHORITY ?? 'http://localhost:8080/auth/realms/torquemind';
const clientId = import.meta.env.VITE_OIDC_CLIENT_ID ?? 'torquemind-web';

/**
 * OIDC client for Keycloak (Authorization Code with PKCE).
 * Tokens stay in memory and are refreshed in the background.
 */
export const userManager = new UserManager({
  authority,
  client_id: clientId,
  redirect_uri: `${window.location.origin}/`,
  post_logout_redirect_uri: `${window.location.origin}/`,
  scope: 'openid profile email',
  userStore: new WebStorageStateStore({
    store: new InMemoryWebStorage(),
  }),
  automaticSilentRenew: true,
});

/** Data carried through the login redirect. */
export type SigninState = { returnTo?: string };
