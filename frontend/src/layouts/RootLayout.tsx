import { AppShell, Burger, Group, NavLink, Title } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { IconCar, IconHome, IconStethoscope } from '@tabler/icons-react';
import { Link, Outlet, useLocation } from 'react-router';
import { UserMenu } from '../auth/UserMenu.tsx';

/** Navigation entries, in display order. */
const navItems = [
  { to: '/', label: 'Home', icon: IconHome },
  { to: '/diagnosis', label: 'Diagnosis', icon: IconStethoscope },
  { to: '/garage', label: 'My garage', icon: IconCar },
];

/** Whether `to` matches the current path; `/` only matches exactly. */
function isActive(pathname: string, to: string): boolean {
  return to === '/' ? pathname === '/' : pathname.startsWith(to);
}

/** App frame: header, navigation (a drawer on phones) and the current page. */
export function RootLayout() {
  const [opened, { toggle, close }] = useDisclosure();
  const { pathname } = useLocation();

  return (
    <AppShell
      header={{ height: 60 }}
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: !opened } }}
      padding="md"
    >
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Group>
            <Burger
              opened={opened}
              onClick={toggle}
              hiddenFrom="sm"
              size="sm"
              aria-label="Toggle navigation"
            />
            <Title order={3}>TorqueMind</Title>
          </Group>
          <UserMenu />
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="xs">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            component={Link}
            to={item.to}
            label={item.label}
            leftSection={<item.icon size={18} stroke={1.5} />}
            active={isActive(pathname, item.to)}
            onClick={close}
          />
        ))}
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}
