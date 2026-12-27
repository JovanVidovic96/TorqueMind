import { Button, Stack, Text, Title } from '@mantine/core';
import { Link } from 'react-router';

/** Public landing page. */
export function HomePage() {
  return (
    <Stack align="flex-start">
      <Title order={1}>TorqueMind</Title>
      <Text>Describe the symptoms, get the likely causes.</Text>
      <Button component={Link} to="/diagnosis">
        Start diagnosis
      </Button>
    </Stack>
  );
}
