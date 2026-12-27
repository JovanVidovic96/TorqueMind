import { createBrowserRouter, type RouteObject } from 'react-router';
import { RequireAuth } from './auth/RequireAuth.tsx';
import { RootLayout } from './layouts/RootLayout.tsx';
import { DiagnosisPage } from './pages/DiagnosisPage.tsx';
import { GaragePage } from './pages/GaragePage.tsx';
import { HomePage } from './pages/HomePage.tsx';
import { NotFoundPage } from './pages/NotFoundPage.tsx';

/**
 * Route table. `/` is public; pages under `RequireAuth` need a login.
 * Exported separately so tests can build a memory router from it.
 */
export const routes: RouteObject[] = [
  {
    path: '/',
    element: <RootLayout />,
    children: [
      { index: true, element: <HomePage /> },
      {
        element: <RequireAuth />,
        children: [
          { path: 'diagnosis', element: <DiagnosisPage /> },
          { path: 'garage', element: <GaragePage /> },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
];

/** Browser router used by the app. */
export const router = createBrowserRouter(routes);
