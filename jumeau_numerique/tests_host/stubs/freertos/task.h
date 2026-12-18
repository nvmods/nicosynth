#pragma once
inline void xTaskCreatePinnedToCore(void(*)(void*),const char*,int,void*,int,void*,int){}
inline void vTaskDelay(int){}
