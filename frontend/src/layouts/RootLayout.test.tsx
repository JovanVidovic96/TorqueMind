/** Tests for the layout and the login flow, with `useAuth` mocked. */
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useAuth } from 'react-oidc-context';
import { createMemoryRouter, RouterProvider } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { routes } from '../router.tsx';
import { renderWithProviders } from '../test/render.tsx';

vi.mock('react-oidc-context', () => ({ useAuth: vi.fn() }));

const signinRedirect = vi.fn();
const signoutRedirect = vi.fn();

/** Make `useAuth` return a guest or a logged-in user. */
function mockAuth(authenticated: boolean) {
  vi.mocked(useAuth).mockReturnValue({
    isLoading: false,
    isAuthenticated: authenticated,
    activeNavigator: undefined,
    error: undefined,
    user: authenticated ? { profile: { name: 'Ana Petrović' } } : null,
    signinRedirect,
    signoutRedirect,
  } as unknown as ReturnType<typeof useAuth>);
}

/** Render the app's routes at `path`. */
function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  return renderWithProviders(<RouterProvider router={router} />);
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe('RootLayout', () => {
  it('shows the page and marks its navigation link as active', () => {
    mockAuth(true);
    renderAt('/garage');

    expect(screen.getByRole('heading', { name: 'My garage' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'My garage' })).toHaveAttribute('data-active');
    expect(screen.getByRole('link', { name: 'Home' })).not.toHaveAttribute('data-active');
  });

  it('shows the not found page for an unknown path', () => {
    mockAuth(false);
    renderAt('/no-such-page');

    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeInTheDocument();
  });
});

describe('authentication', () => {
  it('lets a guest see the home page without redirecting', () => {
    mockAuth(false);
    renderAt('/');

    expect(screen.getByRole('button', { name: 'Log in' })).toBeInTheDocument();
    expect(signinRedirect).not.toHaveBeenCalled();
  });

  it('redirects a guest to Keycloak from a protected page and remembers it', () => {
    mockAuth(false);
    renderAt('/garage?tab=vehicles');

    expect(signinRedirect).toHaveBeenCalledWith({
      state: { returnTo: '/garage?tab=vehicles' },
    });
    expect(screen.queryByRole('heading', { name: 'My garage' })).not.toBeInTheDocument();
  });

  it('shows the user name and logs out through Keycloak', async () => {
    mockAuth(true);
    renderAt('/garage');

    expect(screen.getByText('Ana Petrović')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Log out' }));

    expect(signoutRedirect).toHaveBeenCalledOnce();
  });
});
