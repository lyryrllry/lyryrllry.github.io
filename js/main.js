
$(document).ready(function(){
	"use strict";

	var window_width 	 = $(window).width(),
	window_height 		 = window.innerHeight,
	header_height 		 = $(".default-header").height(),
	header_height_static = $(".site-header.static").outerHeight(),
	fitscreen 			 = window_height - header_height;


	$(".fullscreen").css("height", window_height)
	$(".fitscreen").css("height", fitscreen);

  //-------- Active Sticky Js ----------//
     if ($.fn.sticky) {
         $(".default-header").sticky({topSpacing:0});
     }

  
  //------- Active Nice Select --------//
     if ($.fn.niceSelect) {
         $('select').niceSelect();
     }
    


    if ($.fn.owlCarousel) {
        $('.active-slider').owlCarousel({
            center: true,
            items:1,
            loop:true
        });
        $('.next-trigger').click(function() {
            $(".active-slider").trigger('next.owl.carousel');
        });
        $('.prev-trigger').click(function() {
            $(".active-slider").trigger('prev.owl.carousel');
        });
    }



     
   // -------   Active Mobile Menu-----//

  $(".menu-bar").on('click', function(e){
      e.preventDefault();
      $("nav").toggleClass('hide');
      $("span", this).toggleClass("lnr-menu lnr-cross");
      $(".main-menu").addClass('mobile-menu');
  });


  $('.nav-item a:first').tab('show');


   if(document.getElementById("default-select")){
      $('.img-pop-up').magnificPopup({
          type: 'image',
          gallery:{
          enabled:true
          }
      });  
  };


  var connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  var mobileViewport = window.matchMedia ?
      window.matchMedia('(max-width: 767px)').matches : window_width <= 767;
  var compactPreviews = mobileViewport || !!(connection &&
      (connection.saveData || /^(slow-2g|2g|3g)$/.test(connection.effectiveType)));
  var previewLinks = $('.gal a[data-preview]');
  if (previewLinks.length) {
      // Choose once without overwriting either declared preview variant.
      previewLinks.each(function() {
          var link = $(this);
          link.attr('data-lightbox-preview', compactPreviews ?
              (link.attr('data-preview-mobile') || link.attr('data-preview')) :
              link.attr('data-preview'));
      });
      var originalLink = $('<a>', {
          'class': 'sl-original-link',
          target: '_blank',
          rel: 'noopener',
          text: '查看原图 / Open original'
      });
      var originalToolbar = $('<div>', {'class': 'sl-original-toolbar'})
          .append(originalLink);

      // Keep native link behavior, without triggering the lightbox's document
      // close handler or its image drag/swipe handlers.
      originalToolbar.on('click touchstart mousedown', function(event) {
          event.stopPropagation();
      });
      previewLinks.on('show.simplelightbox changed.simplelightbox', function() {
          originalLink.attr('href', $(this).attr('href'));
          originalToolbar.appendTo('body').show();
      }).on('change.simplelightbox', function() {
          originalToolbar.hide();
      }).on('close.simplelightbox', function() {
          originalToolbar.detach();
      });
      previewLinks.simpleLightbox({
          sourceAttr: 'data-lightbox-preview',
          fileExt: 'webp|png|jpg|jpeg|gif',
          preloading: false
      });
  }
  var originalGalleryLinks = $('.gal a').not('[data-preview]');
  if (originalGalleryLinks.length) {
      originalGalleryLinks.simpleLightbox();
  }

  // Hidden slides stay lazy until they are about to be displayed.
  var photoCarousel = $('#carouselExampleIndicators');
  if (photoCarousel.find('.carousel-photo').length) {
      var reducedMotion = window.matchMedia &&
          window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      var autoplay = !compactPreviews && !reducedMotion;
      photoCarousel.carousel({interval: autoplay ? 5000 : false});
      photoCarousel.on('slide.bs.carousel', function(event) {
          $(event.relatedTarget).find('.carousel-photo').attr('loading', 'eager');
      });
      if ('IntersectionObserver' in window && autoplay) {
          var carouselObserver = new IntersectionObserver(function(entries) {
              photoCarousel.carousel(entries[0].isIntersecting ? 'cycle' : 'pause');
          });
          carouselObserver.observe(photoCarousel[0]);
      }
  }


  // Select all links with hashes
  $('.main-menubar a[href*="#"]')
    // Remove links that don't actually link to anything
    .not('[href="#"]')
    .not('[href="#0"]')
    .click(function(event) {
      // On-page links
      if (
        location.pathname.replace(/^\//, '') == this.pathname.replace(/^\//, '') 
        && 
        location.hostname == this.hostname
      ) {
        // Figure out element to scroll to
        var target = $(this.hash);
        target = target.length ? target : $('[name=' + this.hash.slice(1) + ']');
        // Does a scroll target exist?
        if (target.length) {
          // Only prevent default if animation is actually gonna happen
          event.preventDefault();
          $('html, body').animate({
            scrollTop: target.offset().top-68
          }, 1000, function() {
            // Callback after animation
            // Must change focus!
            var $target = $(target);
            $target.focus();
            if ($target.is(":focus")) { // Checking if the target was focused
              return false;
            } else {
              $target.attr('tabindex','-1'); // Adding tabindex for elements not focusable
              $target.focus(); // Set focus again
            };
          });
        }
      }
    });


      if ($.fn.datepicker) {
          $( "#datepicker" ).datepicker();
          $( "#datepicker2" ).datepicker();
      }

    

      // -------   Mail Send ajax

         $(document).ready(function() {
            var form = $('#myForm'); // contact form
            var submit = $('.submit-btn'); // submit button
            var alert = $('.alert-msg'); // alert div for show alert message

            // form submit event
            form.on('submit', function(e) {
                e.preventDefault(); // prevent default form submit

                $.ajax({
                    url: 'mail.php', // form action url
                    type: 'POST', // form submit method get/post
                    dataType: 'html', // request type html/json/xml
                    data: form.serialize(), // serialize form data
                    beforeSend: function() {
                        alert.fadeOut();
                        submit.html('Sending....'); // change submit button text
                    },
                    success: function(data) {
                        alert.html(data).fadeIn(); // fade in response data
                        form.trigger('reset'); // reset form
                        submit.attr("style", "display: none !important");; // reset submit button text
                    },
                    error: function(e) {
                        console.log(e)
                    }
                });
            });
        });


 });
