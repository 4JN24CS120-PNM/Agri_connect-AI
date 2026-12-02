import React, { createContext, useContext, useState } from 'react';

const AssistantContext = createContext();

export const AssistantProvider = ({ children }) => {
  const [isWidgetOpen, setIsWidgetOpen] = useState(false);
  const [widgetMode, setWidgetMode] = useState('chat'); // 'chat' | 'profile_builder'
  const [profileConfig, setProfileConfig] = useState({
    role: 'FARMER',
    initialProfile: {},
    isExistingProfile: false,
    mode: 'create',
    onComplete: null
  });

  const openVoiceProfileBuilder = ({
    role = 'FARMER',
    initialProfile = {},
    isExistingProfile = false,
    mode = isExistingProfile ? 'ask_intent' : 'create',
    onComplete = null
  } = {}) => {
    setProfileConfig({
      role,
      initialProfile,
      isExistingProfile,
      mode,
      onComplete
    });
    setWidgetMode('profile_builder');
    setIsWidgetOpen(true);
  };

  const openChatAssistant = () => {
    setWidgetMode('chat');
    setIsWidgetOpen(true);
  };

  const closeAssistant = () => {
    setIsWidgetOpen(false);
  };

  return (
    <AssistantContext.Provider
      value={{
        isWidgetOpen,
        setIsWidgetOpen,
        widgetMode,
        setWidgetMode,
        profileConfig,
        openVoiceProfileBuilder,
        openChatAssistant,
        closeAssistant
      }}
    >
      {children}
    </AssistantContext.Provider>
  );
};

export const useAssistant = () => useContext(AssistantContext);
