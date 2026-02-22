import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('accessToken');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = localStorage.getItem('refreshToken');
        const response = await axios.post(`${API_BASE_URL}/api/auth/refresh`, {
          refreshToken,
        });

        const { accessToken } = response.data.data;
        localStorage.setItem('accessToken', accessToken);

        originalRequest.headers.Authorization = `Bearer ${accessToken}`;
        return api(originalRequest);
      } catch (refreshError) {
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export const authApi = {
  login: (email: string, password: string) =>
    api.post('/api/auth/login', { email, password }),
  register: (data: { email: string; password: string; displayName: string }) =>
    api.post('/api/auth/register', data),
  logout: () => api.post('/api/auth/logout'),
  getProfile: () => api.get('/api/auth/profile'),
};

export const marketApi = {
  getQuote: (symbol: string) => api.get(`/api/market/quote/${symbol}`),
  getQuotes: (symbols: string[]) =>
    api.get(`/api/market/quotes?symbols=${symbols.join(',')}`),
  getDepth: (symbol: string) => api.get(`/api/market/depth/${symbol}`),
  getStatus: () => api.get('/api/market/status'),
};

export const tradingApi = {
  placeOrder: (order: any) => api.post('/api/trading/orders', order),
  getOrders: (status?: string) =>
    api.get('/api/trading/orders', { params: { status } }),
  cancelOrder: (orderId: string) => api.delete(`/api/trading/orders/${orderId}`),
  getPositions: (isOpen: boolean = true) =>
    api.get('/api/trading/positions', { params: { isOpen } }),
};

export const portfolioApi = {
  getSummary: () => api.get('/api/portfolio/summary'),
  getHoldings: () => api.get('/api/portfolio/holdings'),
  getPerformance: () => api.get('/api/portfolio/performance'),
  refresh: () => api.post('/api/portfolio/refresh'),
};

export const vmeApi = {
  getBalance: () => api.get('/api/vme/balance'),
  getTransactions: (page: number = 1, limit: number = 50) =>
    api.get('/api/vme/transactions', { params: { page, limit } }),
  resetAccount: () => api.post('/api/vme/reset'),
};

export const watchlistApi = {
  getWatchlists: () => api.get('/api/watchlist'),
  createWatchlist: (name: string) => api.post('/api/watchlist', { name }),
  getWatchlist: (id: string) => api.get(`/api/watchlist/${id}`),
  addSymbol: (watchlistId: string, data: any) =>
    api.post(`/api/watchlist/${watchlistId}/symbols`, data),
  removeSymbol: (symbolId: string) =>
    api.delete(`/api/watchlist/symbols/${symbolId}`),
  deleteWatchlist: (id: string) => api.delete(`/api/watchlist/${id}`),
  searchSymbols: (query: string) =>
    api.get('/api/watchlist/search/symbols', { params: { q: query } }),
};
