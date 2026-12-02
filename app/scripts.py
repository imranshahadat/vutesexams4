# scripts.py — just the raw script text

XHR_SCRIPT = """

const rawText = `Text here`;

function rawToJson(rawText) {
  return JSON.stringify({ question: rawText.trim() });
}

const xhr = new XMLHttpRequest();
xhr.open('POST', 'https://vutesexams4.vercel.app/ask', true);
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