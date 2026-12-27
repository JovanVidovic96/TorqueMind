import { createBrowserRouter, type RouteObject } from 'react-router';
import { RootLayout } from './layouts/RootLayout.tsx';
import { DiagnosisPage } from './pages/DiagnosisPage.tsx';
import { GaragePage } from './pages/GaragePage.tsx';
import { HomePage } from './pages/HomePage.tsx';
import { NotFoundPage } from './pages/NotFoundPage.tsx';

export const routes: RouteObject[] = [
  {
    path: '/',
    element: <RootLayout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'diagnosis', element: <DiagnosisPage /> },
      { path: 'garage', element: <GaragePage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
];

export const router = createBrowserRouter(routes);
