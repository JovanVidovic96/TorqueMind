import { Button, Group, Text } from '@mantine/core';
import { useQueryClient } from '@tanstack/react-query';
import { useAuth } from 'react-oidc-context';

/** Header control: Log in for guests, name and Log out for users. */
export function UserMenu() {
  const auth = useAuth();
  const queryClient = useQueryClient();

  if (auth.isLoading) {
    return null;
  }

  if (!auth.isAuthenticated) {
    return (
      <Button variant="light" onClick={() => void auth.signinRedirect()}>
        Log in
      </Button>
    );
  }

  const name = auth.user?.profile.name ?? auth.user?.profile.preferred_username;

  /** Clears cached data of this user, then ends the Keycloak session. */
  function logOut() {
    queryClient.clear();
    void auth.signoutRedirect();
  }

  return (
    <Group gap="sm">
      <Text size="sm" visibleFrom="sm">
        {name}
      </Text>
      <Button variant="default" onClick={logOut}>
        Log out
      </Button>
    </Group>
  );
}
