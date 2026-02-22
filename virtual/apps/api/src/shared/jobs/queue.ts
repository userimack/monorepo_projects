import { Queue, Worker } from 'bullmq';

export const misSquareoffQueue = new Queue('mis-squareoff', {
  connection: {
    host: 'localhost',
    port: 6379
  }
});

export const positionPnlQueue = new Queue('position-pnl', {
  connection: {
    host: 'localhost',
    port: 6379
  }
});

export function setupWorkers() {
  new Worker('mis-squareoff', async (job) => {
    console.log('Processing MIS squareoff job:', job.id);
  }, {
    connection: {
      host: 'localhost',
      port: 6379
    }
  });

  new Worker('position-pnl', async (job) => {
    console.log('Processing position P&L refresh:', job.id);
  }, {
    connection: {
      host: 'localhost',
      port: 6379
    }
  });
}
