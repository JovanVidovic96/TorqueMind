import { Alert, Center, Loader } from '@mantine/core';
import { useEffect } from 'react';
import { useAuth } from 'react-oidc-context';
import { Outlet, useLocation } from 'react-router';
import type { SigninState } from './userManager.ts';

/**
 * Layout route that shows its pages only to logged-in users and sends
 * guests to Keycloak, remembering the page. UX only: the API enforces access.
 */
export function RequireAuth() {
  const auth = useAuth();
  const location = useLocation();
  const returnTo = location.pathname + location.search;

  const mustSignIn =
    !auth.isLoading && !auth.isAuthenticated && !auth.activeNavigator && !auth.error;

  useEffect(() => {
    if (mustSignIn) {
      const state: SigninState = { returnTo };
      void auth.signinRedirect({ state });
    }
  }, [mustSignIn, returnTo, auth]);

  if (auth.error) {
    return (
      <Alert color="red" title="Sign-in failed">
        The login service is not reachable. Try again later.
      </Alert>
    );
  }

  if (!auth.isAuthenticated) {
    return (
      <Center py="xl">
        <Loader />
      </Center>
    );
  }

  return <Outlet />;
}
