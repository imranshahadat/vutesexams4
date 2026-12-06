# scripts.py — just the raw script text

XHR_SCRIPT = """

function askone(text) {
  const xhr = new XMLHttpRequest();
  xhr.open('POST', 'https://vutesexams4.vercel.app/ask', true);
  xhr.setRequestHeader('Content-Type', 'application/json');
  
  xhr.onload = function() {
    if (xhr.status === 200) {
      console.log(JSON.parse(xhr.responseText));
    } else {
      console.error('Error:', xhr.status, xhr.responseText);
    }
  };
  
  xhr.onerror = function() {
    console.error('Network Error');
  };
  
  xhr.send(JSON.stringify({ question: text }));
}




___________


function askOne(text) {
  const xhr = new XMLHttpRequest();
  xhr.open('POST', 'https://vutesexams4.vercel.app/ask/stream', true);
  xhr.setRequestHeader('Content-Type', 'application/json');

  let received = 0;

  xhr.onprogress = function () {
    // only the NEW text that arrived since the last event
    const chunk = xhr.responseText.substring(received);
    received = xhr.responseText.length;
    console.log(chunk);                     // token arrives here, one by one
    // e.g. answerBox.textContent = xhr.responseText;  // live update
  };

  xhr.onload = function () {
    if (xhr.status === 200) {
      console.log('DONE:', xhr.responseText);          // full answer, plain text
    } else {
      console.error('Error:', xhr.status, xhr.responseText);
    }
  };

  xhr.onerror = function () {
    console.error('Network Error');
  };

  xhr.send(JSON.stringify({ question: text }));
}




_____________


function askone(text) {
  const xhr = new XMLHttpRequest();
  xhr.open('POST', 'https://vutesexams4.vercel.app/ask', true);
  xhr.setRequestHeader('Content-Type', 'application/json');

  xhr.onload = function () {
    if (xhr.status === 200) {
      const data = JSON.parse(xhr.responseText);   // { question, answer }
      console.log('DONE:', data.answer);           // A. 3 / B. Integers / A. FA
      // answerBox.textContent = data.answer;      // put it on the page
    } else {
      console.error('Error:', xhr.status, xhr.responseText);
    }
  };

  xhr.onerror = function () {
    console.error('Network Error');
  };

  xhr.send(JSON.stringify({ question: text }));
}

"""