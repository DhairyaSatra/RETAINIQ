# Uplift model

## What uplift means
Uplift is the extra chance that a customer visits the website because they got the e-mail. It is the difference between the predicted visit rate with the e-mail and without it. It can be estimated here because the experiment assigned e-mails at random.

## How the uplift model works
The uplift model is a T-learner: one logistic regression is trained on e-mailed customers, another on the control group, and the uplift is the difference between their predictions. All predictions are out-of-fold over 5 folds.

## Women's campaign result
Sending the women's e-mail to everyone raises visits by 4.5 points. Sending it to the top 30% picked by the model raises visits by 7.5 points in that group. The Qini confidence interval is above zero, so targeting reliably beats choosing at random.

## Men's campaign result
Sending the men's e-mail to everyone raises visits by 7.7 points. The model's top 30% shows 8.3 points, but the Qini confidence interval includes zero, so targeting is not reliably better than choosing at random. The simplest choice is to e-mail everyone.

## What the uplift model does not cover
The outcome is website visits, not sales or profit. The model does not account for the cost of sending e-mails or for customers unsubscribing.
