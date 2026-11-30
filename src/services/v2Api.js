const ROOT = '/api/v2';
const contexts = ['client', 'operator', 'platform'];
export const SESSION_EVENT = 'temfyla:v2-session';
const revisions = Object.fromEntries(contexts.map((context) => [context, 0]));

export function tokenFor(context) {
  try { return localStorage.getItem(`temfyla_v2_${context}_token`); } catch { return null; }
}

export function endSession(context) {
  revisions[context] += 1;
  try { localStorage.removeItem(`temfyla_v2_${context}_token`); } catch { /* Reset UI as well. */ }
  window.dispatchEvent(new CustomEvent(SESSION_EVENT, { detail: context }));
}

export class ApiError extends Error {
  constructor(message, status) { super(message); this.name = 'ApiError'; this.status = status; }
}

export async function api(path, { context, body, headers, ...options } = {}) {
  const token = context ? tokenFor(context) : null;
  if (context && !token) throw new ApiError('Entre na sua conta para continuar.', 401);
  let response;
  try { response = await fetch(`${ROOT}${path}`, {
    ...options,
    headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}), ...headers },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  }); } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new ApiError('Não foi possível conectar ao servidor. Confira sua conexão e tente novamente.', 0);
  }
  if (context && tokenFor(context) !== token) throw new DOMException('Sessão alterada.', 'AbortError');
  let data;
  try { data = response.status === 204 ? null : await response.json(); }
  catch { throw new ApiError('O serviço retornou uma resposta inválida. Tente novamente.', response.status); }
  if (!response.ok) {
    if (response.status === 401 && context) endSession(context);
    const detail = typeof data?.detail === 'string' ? data.detail : typeof data?.message === 'string' ? data.message : null;
    throw new ApiError(detail || (response.status === 403 ? 'Sua conta não tem permissão para esta ação.' : 'Não foi possível concluir. Confira os dados e tente novamente.'), response.status);
  }
  return data;
}

export async function signIn(context, email, password, signal) {
  const revision = revisions[context];
  const data = await api('/auth/login', { method: 'POST', body: { email: email.trim(), password, context }, signal });
  if (!contexts.includes(context) || !data?.access_token || !data.user?.contexts?.includes(context)) {
    throw new ApiError('Esta conta não tem acesso à área selecionada.', 403);
  }
  if (signal?.aborted || revisions[context] !== revision) throw new DOMException('Login cancelado.', 'AbortError');
  try {
    localStorage.setItem(`temfyla_v2_${context}_token`, data.access_token);
    if (tokenFor(context) !== data.access_token) throw new Error();
  } catch { throw new ApiError('Permita o armazenamento do navegador para entrar.', 400); }
  window.dispatchEvent(new CustomEvent(SESSION_EVENT, { detail: context }));
  return data.user;
}

export async function currentUser(context, signal) {
  if (!tokenFor(context)) return null;
  const user = await api('/auth/me', { context, signal });
  if (!user?.contexts?.includes(context)) { endSession(context); return null; }
  return user;
}

export function listItems(data) { return Array.isArray(data) ? data : data?.items || []; }

export function requestId(key) {
  const storageKey = `temfyla_v2_request:${key}`;
  try {
    const value = localStorage.getItem(storageKey) || crypto.randomUUID();
    localStorage.setItem(storageKey, value);
    return { value, done: () => localStorage.removeItem(storageKey) };
  } catch { throw new Error('Permita o armazenamento para repetir o envio com segurança.'); }
}
