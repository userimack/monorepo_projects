import { create } from 'zustand';
import { io, Socket } from 'socket.io-client';

interface Quote {
  symbol: string;
  ltp: string;
  change: string;
  changePct: string;
  open: string;
  high: string;
  low: string;
  close: string;
  volume: number;
}

interface MarketState {
  quotes: Record<string, Quote>;
  socket: Socket | null;
  isConnected: boolean;
  connect: (token: string) => void;
  disconnect: () => void;
  subscribe: (symbols: string[]) => void;
  unsubscribe: (symbols: string[]) => void;
}

export const useMarketStore = create<MarketState>((set, get) => ({
  quotes: {},
  socket: null,
  isConnected: false,

  connect: (token: string) => {
    const socket = io(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001', {
      auth: { token },
      transports: ['websocket', 'polling'],
    });

    socket.on('connect', () => {
      set({ isConnected: true });
    });

    socket.on('disconnect', () => {
      set({ isConnected: false });
    });

    socket.on('tick', (data: Quote) => {
      set((state) => ({
        quotes: {
          ...state.quotes,
          [data.symbol]: data,
        },
      }));
    });

    set({ socket });
  },

  disconnect: () => {
    const { socket } = get();
    if (socket) {
      socket.disconnect();
      set({ socket: null, isConnected: false });
    }
  },

  subscribe: (symbols: string[]) => {
    const { socket } = get();
    if (socket && socket.connected) {
      const rooms = symbols.map((symbol) => `tick:${symbol}`);
      socket.emit('subscribe', { rooms });
    }
  },

  unsubscribe: (symbols: string[]) => {
    const { socket } = get();
    if (socket && socket.connected) {
      const rooms = symbols.map((symbol) => `tick:${symbol}`);
      socket.emit('unsubscribe', { rooms });
    }
  },
}));
