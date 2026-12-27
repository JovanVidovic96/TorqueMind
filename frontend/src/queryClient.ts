import { QueryClient } from '@tanstack/react-query';

/** Cache for server data with app-wide defaults for every query. */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});
