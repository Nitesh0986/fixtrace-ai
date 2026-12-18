import "@testing-library/jest-dom";

// Polyfill ResizeObserver for Recharts / responsive UI tests in JSDOM
class ResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = ResizeObserverMock;
