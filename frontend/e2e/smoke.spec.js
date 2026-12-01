const {test,expect}=require("@playwright/test");
test("login screen",async({page})=>{
 await page.goto(process.env.E2E_URL||"http://localhost:3000");
 await expect(page.getByRole("heading",{name:"Sign in"})).toBeVisible();
 await page.getByRole("button",{name:"Register a clinic"}).click();
 await expect(page.getByLabel("Clinic name")).toBeVisible();
});
