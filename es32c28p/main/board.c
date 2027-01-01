#include "board.h"
#include "imu.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "esp_heap_caps.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <string.h>
#include <stdlib.h>

#define LCD_CS 10
#define LCD_DC 46
#define LCD_CLK 12
#define LCD_MOSI 11
#define LCD_MISO 13
#define LCD_BL 45
#define TOUCH_SDA 16
#define TOUCH_SCL 15
#define TOUCH_RST 18
#define TOUCH_INT 17
#define TOUCH_ADDR 0x38
#define STRIP_ROWS 16
static spi_device_handle_t spi;
static i2c_master_dev_handle_t touch;
static bool touch_ok;
static uint16_t *canvas;
static uint8_t *strip;
static const char *TAG="ES3C28P";
static void wait_ms(unsigned ms){vTaskDelay(pdMS_TO_TICKS(ms)+1);}
static void spi_write(bool data,const void *buf,size_t len) {
    if(!len)return;
    gpio_set_level(LCD_DC,data);
    spi_transaction_t t={.length=len*8,.tx_buffer=buf};
    if(len<=4){ t.flags=SPI_TRANS_USE_TXDATA;memcpy(t.tx_data,buf,len); }
    ESP_ERROR_CHECK(spi_device_polling_transmit(spi,&t));
}
static void command(uint8_t cmd,const uint8_t *data,size_t n){
    spi_write(false,&cmd,1);spi_write(true,data,n);
}
#define CMD(c,...) do { const uint8_t p[]={__VA_ARGS__}; command(c,p,sizeof(p)); }while(0)
static void lcd_init(void){
    gpio_set_direction(LCD_DC,GPIO_MODE_OUTPUT);
    gpio_set_direction(LCD_BL,GPIO_MODE_OUTPUT);gpio_set_level(LCD_BL,0);
    spi_bus_config_t bus={.mosi_io_num=LCD_MOSI,.miso_io_num=LCD_MISO,.sclk_io_num=LCD_CLK,
        .quadwp_io_num=-1,.quadhd_io_num=-1,.data4_io_num=-1,.data5_io_num=-1,.data6_io_num=-1,.data7_io_num=-1,
        .max_transfer_sz=LCD_W*STRIP_ROWS*2};
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST,&bus,SPI_DMA_CH_AUTO));
    spi_device_interface_config_t dev={.clock_speed_hz=20*1000*1000,.mode=0,.spics_io_num=LCD_CS,.queue_size=1};
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST,&dev,&spi));
    // LCD reset is physically shared with ESP32-S3 EN. Software reset instead.
    command(0x01,NULL,0);wait_ms(150);
    CMD(0xCF,0x00,0xC1,0x30);CMD(0xED,0x64,0x03,0x12,0x81);
    CMD(0xE8,0x85,0x00,0x78);CMD(0xCB,0x39,0x2C,0x00,0x34,0x02);
    CMD(0xF7,0x20);CMD(0xEA,0x00,0x00);
    CMD(0xC0,0x23);CMD(0xC1,0x10);CMD(0xC5,0x3E,0x28);CMD(0xC7,0x86);
    CMD(0x36,LCD_MADCTL);CMD(0x3A,0x55);CMD(0xB1,0x00,0x18);
    CMD(0xB6,0x08,0x82,0x27);CMD(0xF2,0x00);CMD(0x26,0x01);
    CMD(0xE0,0x0F,0x31,0x2B,0x0C,0x0E,0x08,0x4E,0xF1,0x37,0x07,0x10,0x03,0x0E,0x09,0x00);
    CMD(0xE1,0x00,0x0E,0x14,0x03,0x11,0x07,0x31,0xC1,0x48,0x08,0x0F,0x0C,0x31,0x36,0x0F);
    command(LCD_INVERT?0x21:0x20,NULL,0);
    command(0x11,NULL,0);wait_ms(150);command(0x29,NULL,0);
    canvas=heap_caps_calloc(LCD_W*LCD_H,sizeof(uint16_t),MALLOC_CAP_8BIT);
    strip=heap_caps_malloc(LCD_W*STRIP_ROWS*2,MALLOC_CAP_DMA|MALLOC_CAP_INTERNAL);
    if(!canvas||!strip){ESP_LOGE(TAG,"LCD buffer allocation failed");abort();}
    lcd_present();gpio_set_level(LCD_BL,1);
}
static void touch_init(void){
    gpio_set_direction(TOUCH_RST,GPIO_MODE_OUTPUT);gpio_set_level(TOUCH_RST,0);
    wait_ms(10);gpio_set_level(TOUCH_RST,1);wait_ms(200);
    gpio_set_direction(TOUCH_INT,GPIO_MODE_INPUT);
    gpio_set_pull_mode(TOUCH_INT,GPIO_PULLUP_ONLY);
    i2c_master_bus_config_t bus={.i2c_port=I2C_NUM_0,.sda_io_num=TOUCH_SDA,.scl_io_num=TOUCH_SCL,
      .clk_source=I2C_CLK_SRC_DEFAULT,.glitch_ignore_cnt=7,.flags.enable_internal_pullup=true};
    i2c_master_bus_handle_t handle;
    esp_err_t err=i2c_new_master_bus(&bus,&handle);
    if(err!=ESP_OK) {ESP_LOGE(TAG,"I2C init: %s",esp_err_to_name(err));return;}
    ESP_LOGI(TAG,"I2C scan: SDA GPIO%d, SCL GPIO%d",TOUCH_SDA,TOUCH_SCL);
    unsigned found=0;
    for(unsigned addr=0x08;addr<=0x77;addr++){
        err=i2c_master_probe(handle,addr,15);
        if(err==ESP_OK){ESP_LOGI(TAG,"I2C ACK: 0x%02X",addr);found++;}
        else if(err!=ESP_ERR_NOT_FOUND){
            ESP_LOGW(TAG,"I2C scan stopped at 0x%02X: %s",addr,esp_err_to_name(err));
            break;
        }
    }
    ESP_LOGI(TAG,"I2C scan: %u responding addresses",found);
    imu_init(handle); // same I2C controller and pins as touch
    err=i2c_master_probe(handle,TOUCH_ADDR,50);
    if(err!=ESP_OK){ESP_LOGE(TAG,"No FT6336G: %s",esp_err_to_name(err));return;}
    i2c_device_config_t dev={.dev_addr_length=I2C_ADDR_BIT_LEN_7,.device_address=TOUCH_ADDR,.scl_speed_hz=100000};
    err=i2c_master_bus_add_device(handle,&dev,&touch);
    touch_ok=err==ESP_OK;
    if(touch_ok)ESP_LOGI(TAG,"Touch ready at 0x%02X",TOUCH_ADDR);
    else ESP_LOGE(TAG,"Touch init: %s",esp_err_to_name(err));
}
void board_init(void){
    gpio_set_level(1,1);gpio_set_direction(1,GPIO_MODE_OUTPUT); // disable unused audio amp
    gpio_set_direction(0,GPIO_MODE_INPUT);gpio_set_pull_mode(0,GPIO_PULLUP_ONLY);
    lcd_init();touch_init();
}
bool touch_ready(void){return touch_ok;}
bool touch_read(int *x,int *y){
    if(!touch_ok)return false;
    uint8_t reg=0x02,p[5];
    if(i2c_master_transmit_receive(touch,&reg,1,p,sizeof(p),20)!=ESP_OK) return false;
    if((p[0]&0x0f)==0 || (p[0]&0x0f)>2 || (p[1]>>6)==1)return false;
    int tx=((p[1]&0x0f)<<8)|p[2],ty=((p[3]&0x0f)<<8)|p[4];
    if(TOUCH_SWAP_XY){int t=tx;tx=ty;ty=t;}
    if(TOUCH_MIRROR_X)tx=LCD_W-1-tx;
    if(TOUCH_MIRROR_Y)ty=LCD_H-1-ty;
    if(tx<0||ty<0||tx>=LCD_W||ty>=LCD_H)return false;
    *x=tx;*y=ty;return true;
}
void lcd_present_rows(int start_y,int rows_total){
    if(start_y<0||rows_total<=0||start_y>=LCD_H)return;
    const int limit=start_y+rows_total<LCD_H?start_y+rows_total:LCD_H;
    for(int y=start_y;y<limit;y+=STRIP_ROWS){
        int rows=limit-y<STRIP_ROWS?limit-y:STRIP_ROWS;
        int end=y+rows-1;
        const unsigned last_x=LCD_W-1;
        uint8_t a[]={0,0,last_x>>8,last_x&255},b[]={y>>8,y&255,end>>8,end&255};
        command(0x2A,a,4);command(0x2B,b,4);command(0x2C,NULL,0);
        for(int i=0;i<rows*LCD_W;i++){uint16_t c=canvas[y*LCD_W+i];strip[i*2]=c>>8;strip[i*2+1]=c;}
        spi_write(true,strip,rows*LCD_W*2);
    }
}
void lcd_present(void){lcd_present_rows(0,LCD_H);}
void fill_rect(int x,int y,int w,int h,uint16_t c){
    int xx=x+w,yy=y+h;if(x<0)x=0;if(y<0)y=0;if(xx>LCD_W)xx=LCD_W;if(yy>LCD_H)yy=LCD_H;
    for(int j=y;j<yy;j++)for(int i=x;i<xx;i++)canvas[j*LCD_W+i]=c;
}
// Compact 5x7 font: uppercase ASCII, digits and punctuation used by this screen.
static const uint8_t font[36][7]={
    {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
    {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},
    {14,16,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},{14,17,17,15,1,1,14},
    {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},
    {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
    {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
    {7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4},{31,1,2,4,8,16,31}
};
void text_draw(int x,int y,const char *s,int scale,uint16_t color){
    for(;*s;s++,x+=6*scale){
        char c=*s;
        const uint8_t *g=NULL;
        uint8_t punct[7]={0};
        if(c>='0'&&c<='9')g=font[c-'0'];
        else if(c>='A'&&c<='Z')g=font[10+c-'A'];
        else if(c=='-'){punct[3]=31;g=punct;}
        else if(c==':'){punct[2]=4;punct[4]=4;g=punct;}
        else if(c=='.'){punct[6]=4;g=punct;}
        else if(c=='+'){punct[2]=4;punct[3]=14;punct[4]=4;g=punct;}
        else if(c=='/'){for(int j=0;j<7;j++)punct[j]=1<<(j*4/6);g=punct;}
        else if(c=='>'){punct[1]=8;punct[2]=4;punct[3]=2;punct[4]=4;punct[5]=8;g=punct;}
        if(g)for(int row=0;row<7;row++)for(int col=0;col<5;col++)if(g[row]&(1<<(4-col)))
            fill_rect(x+col*scale,y+row*scale,scale,scale,color);
    }
}
void text_center(int y,const char *s,int scale,uint16_t c){
    int w=strlen(s)*6*scale-scale;
    text_draw((LCD_W-w)/2,y,s,scale,c);
}
