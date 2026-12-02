# scripts.py — just the raw script text

XHR_SCRIPT = """

const rawText = `raw text to be sent to the server`;

function rawToJson(rawText) {
  return JSON.stringify({ question: rawText.trim() });
}

const xhr = new XMLHttpRequest();
xhr.open('POST', 'http://127.0.0.1:8000/ask', true);
xhr.setRequestHeader('Content-Type', 'application/json');
xhr.onload = function() {
  if (xhr.status === 200) {
    console.log('Success:', JSON.parse(xhr.responseText));
  } else {
    console.error('Error:', xhr.status, xhr.responseText);
  }
};
xhr.send(rawToJson(rawText)); 

"""