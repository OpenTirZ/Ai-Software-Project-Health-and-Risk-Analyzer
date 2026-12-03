import '@testing-library/jest-dom';
import { afterEach, beforeEach } from 'vitest';

declare const jsdom: { window: Window } | undefined;

const storageSource =
  typeof jsdom !== 'undefined' && jsdom?.window
    ? jsdom.window
    : typeof window !== 'undefined'
      ? window
      : undefined;

if (storageSource?.localStorage) {
  Object.defineProperty(globalThis, 'localStorage', {
    value: storageSource.localStorage,
    configurable: true,
    writable: true,
    enumerable: true,
  });
}

if (storageSource?.sessionStorage) {
  Object.defineProperty(globalThis, 'sessionStorage', {
    value: storageSource.sessionStorage,
    configurable: true,
    writable: true,
    enumerable: true,
  });
}

beforeEach(() => {
  if (typeof localStorage !== 'undefined') {
    localStorage.clear();
  }
  if (typeof sessionStorage !== 'undefined') {
    sessionStorage.clear();
  }
});

afterEach(() => {
  if (typeof localStorage !== 'undefined') {
    localStorage.clear();
  }
  if (typeof sessionStorage !== 'undefined') {
    sessionStorage.clear();
  }
});
