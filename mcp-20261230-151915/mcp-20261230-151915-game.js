'use strict';

/* ------------------------------------------------------------------ *
 * Constants + pure scoring logic (no DOM, no side effects)
 * ------------------------------------------------------------------ *
 * Brick: { x, y, w, h }  top-left corner + size
 * Ball:  { x, y, r }     centre + radius
 *
 * Rule: a bounce is an "edge hit" when the ball's centre is within EDGE
 * pixels of the brick's left or right edge, INCLUSIVE (edgeDist <= EDGE);
 * otherwise it is an "inner hit". No contact -> 0 points.
 * ------------------------------------------------------------------ */
const EDGE = 8;        // px band along a brick's left/right edge
const BASE_SCORE = 10; // inner hit
const EDGE_BONUS = 10; // extra points for an edge hit

const W = 640, H = 420;
const COLS = 8, ROWS = 5;
const BRICK_W = 68, BRICK_H = 20, BRICK_GAP = 6, BRICK_TOP = 44;
const BRICK_LEFT = Math.round((W - (COLS * BRICK_W + (COLS - 1) * BRICK_GAP)) / 2); // 27
const START_X = BRICK_LEFT + 3 * (BRICK_W + BRICK_GAP) + EDGE; // 257: exactly on column 4's edge-band boundary

function scoreBounce(ball, brick) {
  const nx = Math.max(brick.x, Math.min(ball.x, brick.x + brick.w));
  const ny = Math.max(brick.y, Math.min(ball.y, brick.y + brick.h));
  const dx = ball.x - nx;
  const dy = ball.y - ny;
  if (dx * dx + dy * dy > ball.r * ball.r) return 0;

  const edgeDist = Math.min(ball.x - brick.x, brick.x + brick.w - ball.x);
  return edgeDist <= EDGE ? BASE_SCORE + EDGE_BONUS : BASE_SCORE;
}

if (typeof window !== 'undefined') window.scoreBounce = scoreBounce;
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    scoreBounce, EDGE, BASE_SCORE, EDGE_BONUS,
    W, H, COLS, ROWS, BRICK_W, BRICK_H, BRICK_GAP, BRICK_TOP, BRICK_LEFT, START_X,
  };
}

/* ------------------------------------------------------------------ *
 * Game (browser only)
 * ------------------------------------------------------------------ */
if (typeof document !== 'undefined') {
  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');
  const scoreEl = document.getElementById('score');
  const logEl = document.getElementById('log');

  const PADDLE_W = 90;
  const PADDLE_H = 12;
  const PADDLE_Y = H - 32;
  const PADDLE_STEP = 28;
  const BALL_R = 6;
  const BALL_SPEED = 240;

  const ROW_COLORS = ['#ff6b6b', '#ffa94d', '#ffd93d', '#69db7c', '#4dabf7'];

  const bricks = [];
  const paddle = { x: START_X - PADDLE_W / 2, y: PADDLE_Y, w: PADDLE_W, h: PADDLE_H };
  const ball = { x: START_X, y: PADDLE_Y - BALL_R - 1, r: BALL_R, vx: 0, vy: 0 };
  const keys = new Set();
  let score = 0;
  let bounces = 0;
  let state = 'ready'; // 'ready' | 'playing' | 'won'

  function buildBricks() {
    bricks.length = 0;
    for (let row = 0; row < ROWS; row++) {
      for (let col = 0; col < COLS; col++) {
        bricks.push({
          x: BRICK_LEFT + col * (BRICK_W + BRICK_GAP),
          y: BRICK_TOP + row * (BRICK_H + BRICK_GAP),
          w: BRICK_W, h: BRICK_H, row, col, alive: true,
        });
      }
    }
  }

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

  function movePaddle(dx) {
    paddle.x = clamp(paddle.x + dx, 0, W - paddle.w);
    if (state === 'ready') restBallOnPaddle();
  }

  function restBallOnPaddle() {
    ball.x = paddle.x + paddle.w / 2;
    ball.y = paddle.y - ball.r - 1;
    ball.vx = 0;
    ball.vy = 0;
  }

  function resetGame() {
    buildBricks();
    score = 0;
    bounces = 0;
    scoreEl.textContent = '0';
    logEl.textContent = '';
    paddle.x = START_X - PADDLE_W / 2;
    state = 'ready';
    restBallOnPaddle();
  }

  function launch() {
    if (state !== 'ready') return;
    ball.vx = 0;
    ball.vy = -BALL_SPEED;
    state = 'playing';
  }

  function addLog(text, edge) {
    const li = document.createElement('li');
    if (edge) li.className = 'edge';
    li.textContent = text;
    logEl.prepend(li);
    while (logEl.children.length > 8) logEl.lastChild.remove();
  }

  function hitBrick(brick) {
    const pts = scoreBounce(ball, brick);
    const edge = pts > BASE_SCORE;
    score += pts;
    bounces++;
    scoreEl.textContent = String(score);
    brick.alive = false;
    const msg = `bounce #${bounces}  row ${brick.row + 1} col ${brick.col + 1}  ${edge ? 'edge hit' : 'inner hit'}  +${pts}`;
    console.log(`[bounce] ball=(${ball.x.toFixed(1)}, ${ball.y.toFixed(1)}) -> ${msg}  score=${score}`);
    addLog(msg, edge);
  }

  function stepBall(dt) {
    ball.x += ball.vx * dt;
    ball.y += ball.vy * dt;

    if (ball.x - ball.r < 0) { ball.x = ball.r; ball.vx = Math.abs(ball.vx); }
    else if (ball.x + ball.r > W) { ball.x = W - ball.r; ball.vx = -Math.abs(ball.vx); }
    if (ball.y - ball.r < 0) { ball.y = ball.r; ball.vy = Math.abs(ball.vy); }

    if (ball.vy > 0 && ball.y + ball.r >= paddle.y && ball.y - ball.r <= paddle.y + paddle.h &&
        ball.x + ball.r >= paddle.x && ball.x - ball.r <= paddle.x + paddle.w) {
      const rel = clamp((ball.x - (paddle.x + paddle.w / 2)) / (paddle.w / 2), -1, 1);
      const angle = rel * (Math.PI / 3);
      ball.vx = Math.sin(angle) * BALL_SPEED;
      ball.vy = -Math.cos(angle) * BALL_SPEED;
      ball.y = paddle.y - ball.r - 1;
    }

    for (const brick of bricks) {
      if (!brick.alive) continue;
      const nx = clamp(ball.x, brick.x, brick.x + brick.w);
      const ny = clamp(ball.y, brick.y, brick.y + brick.h);
      const dx = ball.x - nx;
      const dy = ball.y - ny;
      if (dx * dx + dy * dy > ball.r * ball.r) continue;

      hitBrick(brick);
      const ox = (ball.r + brick.w / 2) - Math.abs(ball.x - (brick.x + brick.w / 2));
      const oy = (ball.r + brick.h / 2) - Math.abs(ball.y - (brick.y + brick.h / 2));
      if (ox < oy) {
        ball.vx = -ball.vx;
        ball.x += ball.vx > 0 ? ox : -ox;
      } else {
        ball.vy = -ball.vy;
        ball.y += ball.vy > 0 ? oy : -oy;
      }
      break;
    }

    if (ball.y - ball.r > H) {
      state = 'ready';
      addLog('missed — press Space to launch again', false);
      restBallOnPaddle();
    } else if (bricks.every((b) => !b.alive)) {
      state = 'won';
      addLog(`board cleared — ${score} points`, true);
    }
  }

  function update(dt) {
    if (state === 'playing') {
      const speed = Math.hypot(ball.vx, ball.vy) || BALL_SPEED;
      const steps = Math.max(1, Math.ceil((speed * dt) / 3));
      for (let i = 0; i < steps && state === 'playing'; i++) stepBall(dt / steps);
    }
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);

    for (const b of bricks) {
      if (!b.alive) continue;
      ctx.fillStyle = ROW_COLORS[b.row % ROW_COLORS.length];
      ctx.fillRect(b.x, b.y, b.w, b.h);
      // inner zone marker: whatever lies inside this dashed outline is an "inner hit"
      ctx.strokeStyle = 'rgba(15, 18, 32, 0.9)';
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.strokeRect(b.x + EDGE + 0.5, b.y + EDGE + 0.5, b.w - 2 * EDGE - 1, b.h - 2 * EDGE - 1);
      ctx.setLineDash([]);
    }

    ctx.fillStyle = '#4dabf7';
    ctx.fillRect(paddle.x, paddle.y, paddle.w, paddle.h);

    ctx.beginPath();
    ctx.arc(ball.x, ball.y, ball.r, 0, Math.PI * 2);
    ctx.fillStyle = '#f8f9fa';
    ctx.fill();

    if (state === 'ready') {
      text('press Space or click to launch');
    } else if (state === 'won') {
      text('board cleared — press Space to play again');
    }
  }

  function text(t) {
    ctx.font = '600 16px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(216, 220, 239, 0.9)';
    ctx.fillText(t, W / 2, H - 70);
  }

  let last = 0;
  function frame(t) {
    const dt = last ? Math.min(0.04, (t - last) / 1000) : 0;
    last = t;
    update(dt);
    draw();
    requestAnimationFrame(frame);
  }

  window.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      if (!keys.has(e.key)) movePaddle(e.key === 'ArrowLeft' ? -PADDLE_STEP : PADDLE_STEP);
      keys.add(e.key);
    } else if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      if (state === 'ready') launch();
      else if (state === 'won') resetGame();
    }
  });
  window.addEventListener('keyup', (e) => keys.delete(e.key));
  canvas.addEventListener('click', () => {
    if (state === 'ready') launch();
    else if (state === 'won') resetGame();
  });

  resetGame();
  requestAnimationFrame(frame);
}
