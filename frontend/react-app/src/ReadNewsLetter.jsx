import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { auth } from "./firebase";
import Wrapper from "./Background";
import newsletterData from "./sample_news_letter.json"; // import JSON

function ReadNewsLetter() {
  const [userEmail, setUserEmail] = useState(null);
  const location = useLocation();
  const queryParams = new URLSearchParams(location.search);
  const id = queryParams.get("id");

  useEffect(() => {
    const unsubscribe = auth.onAuthStateChanged((user) => {
      if (user) setUserEmail(user.email);
      else setUserEmail(null);
    });
    return () => unsubscribe();
  }, []);

  return (
    <Wrapper>
      {userEmail ? (
        userEmail === "sachi.new2002@gmail.com" ? (
          id === "4rygfh38dg" ? (
            <div className=" max-w-2/3 mx-auto p-8 max-h-[85vh] rounded-xl drop-shadow-2xl overflow-scroll text-left bg-white text-black">
              <audio controls className=" mb-6 w-full">
                <source src={`/${id}.wav`} type="audio/wav" />
                Your browser does not support the audio element.
              </audio>
              <p>{newsletterData.intro}</p>

              {newsletterData.sections.map((section, index) => (
                <div key={index}>
                  <br></br>
                  <p>
                    <strong>{section.title}</strong>
                  </p>
                  <p>{section.content}</p>
                </div>
              ))}
              <br></br>

              <p>{newsletterData.outro}</p>
            </div>
          ) : (
            <p>Invalid ID</p>
          )
        ) : (
          <p>You don’t have access to this newsletter.</p>
        )
      ) : (
        <p>No user is logged in.</p>
      )}
    </Wrapper>
  );
}

export default ReadNewsLetter;
