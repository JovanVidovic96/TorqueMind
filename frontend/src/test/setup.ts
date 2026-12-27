/** Runs before every test file: jest-dom matchers, cleanup and browser API mocks. */
import '@testing-library/jest-dom/vitest';

import { cleanup } from '@testing-library/react';
import { afterEach } from 'vitest';

// Remove rendered components so tests do not affect each other.
afterEach(() => {
  cleanup();
});

// Browser APIs Mantine needs that jsdom does not provide.
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: (query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  }),
});

class ResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

window.ResizeObserver = ResizeObserverMock;

// jsdom does not support the pseudo-element argument Mantine may pass.
const { getComputedStyle } = window;
window.getComputedStyle = (element) => getComputedStyle(element);

window.HTMLElement.prototype.scrollIntoView = () => {};
