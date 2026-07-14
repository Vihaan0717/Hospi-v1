import { useEffect } from "react";
import { useDispatch } from "react-redux";
import { fetchHcps } from "./store/crmSlice";
import Header from "./components/Header";
import LogInteractionScreen from "./components/LogInteractionScreen";
import ChatInterface from "./components/ChatInterface";

export default function App() {
  const dispatch = useDispatch();
  useEffect(() => { dispatch(fetchHcps()); }, [dispatch]);
  return (
    <div className="app">
      <Header />
      <main className="layout">
        <section className="main-form">
          <LogInteractionScreen />
        </section>
        <section className="sidebar-chat">
          <ChatInterface />
        </section>
      </main>
    </div>
  );
}