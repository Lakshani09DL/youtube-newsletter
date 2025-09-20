import { useNavigate } from "react-router-dom";
import Wrapper from "./Background";

function NewsLetters() {
  const navigate = useNavigate();

  const handleClick = () => {
    const randomId = "4rygfh38dg";
    navigate(`/read-newsletter?id=${randomId}`);
  };

  return (
    <Wrapper>
      <div
        onClick={handleClick}
        className="w-[300px] aspect-[3/1] bg-white rounded-xl drop-shadow-2xl text-black p-4 flex items-start flex-col overflow-hidden cursor-pointer"
      >
        <div className="font-bold">Hello 👋 This edition brings a...</div>
        <div className="text-sm italic">11 Sep 2025</div>
        <div className="text-sm text-blue-400">Read now..</div>
      </div>
    </Wrapper>
  );
}

export default NewsLetters;
