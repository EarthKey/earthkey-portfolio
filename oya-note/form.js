// 登録フォーム。earthkey.me 以外で開いたときは見本として動き、どこにも送信しない。
(() => {
  const API = 'https://rondo.earthkey.workers.dev/api/subscribe';
  const SITE_KEY = '0x4AAAAAAFRKplkL6m0yabxg'; // 公開用の値。秘密の値はここに書かない
  const SCENARIO = 'kaigo';                      // Rondoのリストの名前。無いと既定のリスト扱いになり断られる
  const SOURCE = 'kaigo-note-v2';                // 同意文の版。同意文を変えたら上げる
  const live = ['earthkey.me', 'www.earthkey.me'].includes(location.hostname);
  const $ = (id) => document.getElementById(id);
  const form = $('form'), email = $('email'), status = $('status'), done = $('done'), button = form.querySelector('button');
  const label = button.textContent;
  let widget;

  const say = (text) => { status.textContent = text; };
  const finish = () => { form.hidden = true; $('form-h').hidden = true; done.hidden = false; done.focus({ preventScroll: true }); document.querySelector('.slip').scrollIntoView({ block: 'start' }); };
  const MESSAGES = {
    invalid_email: 'メールアドレスの形を確かめて、もう一度押してください。',
    turnstile: '自動登録を防ぐ確認が、うまくいきませんでした。もう一度お試しください。',
    rate_limited: '登録が混み合っています。時間をおいて、もう一度お試しください。',
    daily: '今日の受け付けは終わりました。明日の朝9時以降に、もう一度お試しください。',
    scenario: 'ただいま、登録の受け付けを止めています。',
    service_not_configured: 'ただいま、登録の受け付けを止めています。',
    paused: 'ただいま、登録の受け付けを止めています。',
  };

  if (!live) {
    $('preview').hidden = false;
    $('bot').innerHTML = '<div class="bot-sample">ここに、自動登録を防ぐ確認が表示されます</div>';
  } else if (SITE_KEY.startsWith('REPLACE')) {
    button.disabled = true;
    say('ただいま準備中です。');
    return;
  } else {
    window.onBotReady = () => { widget = turnstile.render('#bot', { sitekey: SITE_KEY, language: 'ja', size: 'flexible' }); };
    const s = document.createElement('script');
    s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=onBotReady';
    s.async = true;
    s.onerror = () => say('自動登録を防ぐ確認を読み込めませんでした。通信状態を確かめて、ページを開き直してください。');
    document.head.append(s);
  }

  // HTMLでは押せない状態にしてある。このプログラムが動かないと、アドレスがURLに載るため
  button.disabled = false;
  email.addEventListener('input', () => { email.removeAttribute('aria-invalid'); say(''); });
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    say('');
    email.value = email.value.trim();
    if (!email.value || !email.checkValidity()) {
      email.setAttribute('aria-invalid', 'true');
      say(email.value ? MESSAGES.invalid_email : 'メールアドレスを入れてください。');
      email.focus();
      return;
    }
    if (!live) { finish(); return; }
    const cfToken = widget === undefined ? '' : turnstile.getResponse(widget);
    if (!cfToken) { say('自動登録を防ぐ確認が終わってから、もう一度押してください。'); return; }
    button.disabled = true;
    button.textContent = '送信しています…';
    try {
      const response = await fetch(API, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ email: email.value, website: $('website').value, cfToken, scenario: SCENARIO, source: SOURCE }),
      });
      if (response.ok) { finish(); return; }
      const body = await response.json().catch(() => ({}));
      say(MESSAGES[body.reason] ?? MESSAGES[body.error] ?? '送信できませんでした。時間をおいて、もう一度お試しください。');
      turnstile.reset(widget);
    } catch {
      say('送信できませんでした。通信状態を確かめて、もう一度お試しください。');
      turnstile.reset(widget);
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  });
})();
