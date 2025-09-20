import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Home from "./Home";
import Preferences from "./Preferences";
import NewsLetters from "./NewsLetters";
import ReadNewsLetter from "./ReadNewsLetter";

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/preferences" element={<Preferences />} />
        <Route path="/newsletters" element={<NewsLetters />} />
        <Route path="/read-newsletter" element={<ReadNewsLetter />} />
      </Routes>
    </Router>
  );
}

export default App;
