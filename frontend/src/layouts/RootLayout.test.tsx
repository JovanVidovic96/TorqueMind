import { screen } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router';
import { describe, expect, it } from 'vitest';
import { routes } from '../router.tsx';
import { renderWithProviders } from '../test/render.tsx';

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  return renderWithProviders(<RouterProvider router={router} />);
}

describe('RootLayout', () => {
  it('shows the page and marks its navigation link as active', () => {
    renderAt('/garage');

    expect(screen.getByRole('heading', { name: 'My garage' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'My garage' })).toHaveAttribute('data-active');
    expect(screen.getByRole('link', { name: 'Home' })).not.toHaveAttribute('data-active');
  });

  it('shows the not found page for an unknown path', () => {
    renderAt('/no-such-page');

    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeInTheDocument();
  });
});
